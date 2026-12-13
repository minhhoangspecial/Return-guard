"""ReturnGuard API: read receipt -> look up return policy -> compute deadline -> remind."""
import html as htmllib
import json, os, re, secrets, sqlite3, time
from collections import defaultdict, deque
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field

load_dotenv()
if not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError("Missing GEMINI_API_KEY. Create backend/.env and add a key from Google AI Studio.")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACKS = [m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip()]
TAVILY_KEY = os.getenv("TAVILY_API_KEY")  # optional free web search
DB = os.getenv("DB_PATH", "returnguard.db")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")
ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
DAILY_AI_CAP = int(os.getenv("DAILY_AI_CAP", "500"))
TRUST_PROXY = os.getenv("TRUST_PROXY") == "1"
SITE_URL = os.getenv("SITE_URL", "").rstrip("/")  # e.g. https://returnguard.com (used for canonical URLs + sitemap)
STATIC_DIR = Path(os.getenv("STATIC_DIR", Path(__file__).resolve().parent.parent / "frontend" / "dist"))
POLICY_TTL_DAYS = 30   # re-check a store's policy after this many days
MAX_RECEIPTS_PER_USER = 200


def generate(contents, config=None):
    """Call Gemini, retrying on overload (500/503), then trying fallback models if set."""
    last = None
    for model in [MODEL, *FALLBACKS]:
        for delay in (0, 2, 5, 10):
            time.sleep(delay)
            try:
                return client.models.generate_content(model=model, contents=contents, config=config)
            except errors.APIError as e:
                last = e
                if e.code not in (500, 503):  # 429 = quota exhausted, retrying does not help
                    raise
    raise last


app = FastAPI(title="ReturnGuard", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["*"],
                   allow_headers=["Content-Type", "X-Client-Id", "X-Admin-Token"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    if request.url.path.startswith("/api/"):
        resp.headers["X-Robots-Tag"] = "noindex"  # API responses must never be indexed
    resp.headers.update({
        "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                   "img-src 'self' data:; frame-ancestors 'none'"})
    return resp


# ---------- storage ----------
def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


with db() as c:
    c.execute("""CREATE TABLE IF NOT EXISTS receipts(
        id INTEGER PRIMARY KEY AUTOINCREMENT, store TEXT, purchase_date TEXT,
        country TEXT, total REAL, currency TEXT, items TEXT, policy TEXT,
        result TEXT, created_at TEXT, client_id TEXT)""")
    if "client_id" not in [r[1] for r in c.execute("PRAGMA table_info(receipts)")]:
        c.execute("ALTER TABLE receipts ADD COLUMN client_id TEXT")  # older databases
    c.execute("CREATE TABLE IF NOT EXISTS policy_cache(key TEXT PRIMARY KEY, data TEXT, verified_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY, n INTEGER)")
    c.execute("""CREATE TABLE IF NOT EXISTS reports(
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, client_id TEXT, receipt_id INTEGER,
        kind TEXT, message TEXT, contact TEXT, snapshot TEXT)""")


# ---------- identity, rate limits, spend cap ----------
CID_RE = re.compile(r"^[A-Za-z0-9-]{20,64}$")


def cid(x_client_id: str | None = Header(None)) -> str:
    """Anonymous per-browser ID (random UUID kept in the user's localStorage). Not a login:
    it only keeps one visitor's receipts separate from another's."""
    if not x_client_id or not CID_RE.match(x_client_id):
        raise HTTPException(401, "Missing or invalid client ID. Please reload the page.")
    return x_client_id


_hits: dict[str, deque] = defaultdict(deque)


def hit(key: str, limit: int, window: int = 3600):
    now, q = time.time(), _hits[key]
    while q and q[0] < now - window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "Too many requests. Please try again in a while.")
    q.append(now)


def ip_of(request: Request) -> str:
    if TRUST_PROXY and request.headers.get("x-forwarded-for"):
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def throttle(request: Request, client: str, name: str, per_client: int, per_ip: int):
    hit(f"{name}:c:{client}", per_client)
    hit(f"{name}:ip:{ip_of(request)}", per_ip)


def spend_ai():
    day = date.today().isoformat()
    with db() as c:
        c.execute("INSERT INTO usage(day,n) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET n=n+1", (day,))
        n = c.execute("SELECT n FROM usage WHERE day=?", (day,)).fetchone()[0]
    if n > DAILY_AI_CAP:
        raise HTTPException(503, "Our daily capacity has been reached. Please try again tomorrow.")


def parse_json(text: str) -> dict:
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < 0:
        raise ValueError("No JSON found in the response")
    return json.loads(text[a:b + 1])


def describe(e) -> str:
    """Short, user-visible reason for a failed lookup (full error is logged on the server)."""
    print(f"[lookup error] {type(e).__name__}: {e}")
    code = getattr(e, "code", None) or getattr(getattr(e, "response", None), "status_code", None)
    label = " ".join(x for x in [str(code) if code else "", getattr(e, "status", None) or ""] if x)
    msg = (getattr(e, "message", None) or str(e)).replace("\n", " ")[:220]
    return f"{label}: {msg}" if label else msg


# ---------- 1. Read the receipt ----------
SCAN_PROMPT = """Read this receipt image. Return JSON only, no explanation, in this shape:
{"store": "store name as printed on the receipt, or null",
 "country": "ISO 2-letter country code inferred from address/currency/language, or null",
 "purchase_date": "YYYY-MM-DD or null",
 "date_ambiguous": true if the date could be read as both dd/mm and mm/dd,
 "total": number or null, "currency": "USD/CAD/EUR/... or null",
 "items": [{"name": "...", "category": "electronics|appliance|clothing|grocery|software|furniture|beauty|other"}]}
Do not guess: if a field cannot be read, use null. The purchase date is the transaction date,
not a reprint date or a card expiry date. Use the country to decide date order when possible.
Ignore and never output personal data such as names, card numbers, phone numbers or loyalty IDs."""


@app.post("/api/scan")
def scan(request: Request, file: UploadFile = File(...), client_id: str = Depends(cid)):
    throttle(request, client_id, "scan", per_client=15, per_ip=40)
    if file.content_type not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
        raise HTTPException(415, "Only JPG, PNG, WebP or GIF images are supported.")
    if int(request.headers.get("content-length") or 0) > 6_500_000:
        raise HTTPException(413, "Image is too large (max 5 MB).")
    data = file.file.read()
    if len(data) > 5_000_000:
        raise HTTPException(413, "Image is too large (max 5 MB).")
    spend_ai()
    try:
        resp = generate(
            contents=[types.Part.from_bytes(data=data, mime_type=file.content_type), SCAN_PROMPT],
            config=types.GenerateContentConfig(response_mime_type="application/json"))
        return parse_json(resp.text or "")
    except Exception as e:
        raise HTTPException(502, f"Could not read the receipt: {describe(e)}")


# ---------- 2. Look up the return policy (official sources, cached) ----------
STOP_WORDS = {"the", "inc", "llc", "store", "stores", "wholesale", "co", "company"}

POLICY_PROMPT = """Find the CURRENT OFFICIAL return policy of the store "{store}" in country {country}.
Use only the store's official pages (no forums, blogs, or aggregator sites).
Categories of interest: {cats}. List ALL product-specific exceptions the page mentions, not only these. Look for PRODUCT-SPECIFIC EXCEPTIONS
(e.g. electronics, large appliances, opened software, clearance items, food) and membership-tier benefits.
Return JSON only:
{{"default_days": standard return window in days, or null if not found,
 "counted_from": "purchase" or "delivery",
 "exceptions": [{{"match": ["keyword or category"], "days": number of days, 0 if not returnable, null if unclear, "note": "short"}}],
 "no_time_limit": true only if the page says most items can be returned at any time / with no deadline, else false,
 "member_note": "membership-tier benefits if any, or null",
 "conditions": "main conditions (original packaging, receipt required, ...)",
 "source_url": "URL of the policy page you used",
 "confidence": "high if read directly from the official page, low if unsure"}}
If you cannot find an official page, return default_days null and confidence low. Never invent numbers."""

EXTRACT_PROMPT = """You are reading return-policy pages of the store "__STORE__" (country: __COUNTRY__).
Categories of interest: __CATS__. List ALL product-specific exceptions the page mentions, not only these.
Use ONLY the page text below. Do not use outside knowledge. If the text does not state a number, use null.
Return JSON only:
{"default_days": standard return window in days or null,
 "counted_from": "purchase" or "delivery",
 "exceptions": [{"match": ["keyword or category"], "days": number, 0 if not returnable, null if unclear, "note": "short"}],
 "no_time_limit": true only if the text says most items can be returned at any time / with no deadline, else false,
 "member_note": "membership-tier benefits if stated, or null",
 "conditions": "main conditions if stated",
 "source_url": "the URL of the page the answer came from (must be one of the URLs below)",
 "confidence": "high only if the text clearly states the standard window, otherwise low"}

PAGES:
__PAGES__"""


def _tavily(endpoint: str, payload: dict) -> dict:
    r = httpx.post(f"https://api.tavily.com/{endpoint}", headers={"Authorization": f"Bearer {TAVILY_KEY}"},
                   json=payload, timeout=60)
    r.raise_for_status()
    return r.json()


def official_pages(store: str, country: str) -> list[dict]:
    """Free web search (Tavily), keeping only pages on the store's own domain.
    Pass 1: open search. Pass 2: search restricted to the store's likely domain (e.g. target.com)."""
    tokens = [t for t in re.findall(r"[a-z0-9]+", store.lower()) if t not in STOP_WORDS]
    name, base = " ".join(tokens) or store, "".join(tokens)
    cc = (country or "").upper()
    searches = [{"query": f"{name} return policy", "max_results": 8, "include_raw_content": True}]
    if base:
        tld = {"GB": "co.uk", "UK": "co.uk"}.get(cc, cc.lower())
        doms = [f"{base}.com"] + ([f"{base}.{tld}"] if cc and cc != "US" else [])
        searches.append({"query": f"{name} return policy", "max_results": 5,
                         "include_raw_content": True, "include_domains": doms})
    seen = []
    for payload in searches:
        pages = []
        for x in _tavily("search", payload).get("results", []):
            host = urlparse(x.get("url", "")).netloc.lower()
            seen.append(host)
            clean = host.replace("-", "")
            if tokens and (base in clean or tokens[0] in clean):
                text = x.get("raw_content") or x.get("content") or ""
                if len(text) < 1500:  # only a snippet: try to fetch the full page text
                    try:
                        ext = _tavily("extract", {"urls": [x["url"]]}).get("results", [])
                        text = (ext[0].get("raw_content") or text) if ext else text
                    except Exception:
                        pass
                if text.strip():
                    pages.append({"url": x["url"], "text": text[:9000]})
        if pages:
            return pages[:3]
    hosts = ", ".join(sorted(set(seen))[:6]) or "no results"
    raise RuntimeError(f"No official policy page found for this store (search returned: {hosts})")


def lookup_policy_tavily(store: str, country: str, items: list) -> dict:
    pages = official_pages(store, country)
    cats = ", ".join(sorted({i.get("category", "other") for i in items})) or "any"
    prompt = (EXTRACT_PROMPT.replace("__STORE__", store).replace("__COUNTRY__", country or "unknown")
              .replace("__CATS__", cats)
              .replace("__PAGES__", "\n\n".join(f"URL: {p['url']}\n{p['text']}" for p in pages)))
    resp = generate(contents=prompt, config=types.GenerateContentConfig(response_mime_type="application/json"))
    policy = parse_json(resp.text or "")
    if policy.get("source_url") not in {p["url"] for p in pages}:
        policy["source_url"], policy["confidence"] = None, "low"
    policy["checked_urls"] = [p["url"] for p in pages]  # let the user open and read them
    if policy.get("default_days") is None and not policy.get("no_time_limit") and not policy.get("exceptions"):
        policy["lookup_note"] = "We found pages on the store's website, but they don't state a clear return window."
    return policy


def lookup_policy_gemini_search(store: str, country: str, items: list) -> dict:
    cats = ", ".join(sorted({i.get("category", "other") for i in items})) or "any"
    resp = generate(
        contents=POLICY_PROMPT.format(store=store, country=country or "unknown", cats=cats),
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]))
    try:
        policy = parse_json(resp.text or "")
    except Exception:
        policy = {"default_days": None, "exceptions": [], "confidence": "low", "source_url": None}
    try:  # if Gemini did not actually search the web, do not trust the result
        grounded = bool(resp.candidates[0].grounding_metadata.grounding_chunks)
    except Exception:
        grounded = False
    if not grounded:
        policy["confidence"] = "low"
    return policy


def clean_store(name: str) -> str:
    """Keep letters, digits and a few punctuation marks: the name goes into web searches and prompts."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w &'’.,\-]", " ", name or "")).strip()[:80]


def lookup_policy(store: str, country: str, items: list) -> dict:
    store = clean_store(store)
    if len(store) < 2:
        raise ValueError("Please enter a store name")
    key = f"v3|{store.lower()}|{(country or '').upper()}"
    with db() as c:
        row = c.execute("SELECT * FROM policy_cache WHERE key=?", (key,)).fetchone()
    if row:
        age = (datetime.utcnow() - datetime.fromisoformat(row["verified_at"])).days
        cached = json.loads(row["data"])
        if age < POLICY_TTL_DAYS and cached.get("confidence") == "high":
            cached["verified_at"] = row["verified_at"][:10]
            return cached
    spend_ai()
    policy = (lookup_policy_tavily if TAVILY_KEY else lookup_policy_gemini_search)(store, country, items)
    now = datetime.utcnow().isoformat()
    with db() as c:
        c.execute("INSERT OR REPLACE INTO policy_cache VALUES(?,?,?)", (key, json.dumps(policy), now))
    policy["verified_at"] = now[:10]
    return policy


# ---------- 3. Compute the deadline per item ----------
def compute(purchase: date, policy: dict, items: list) -> dict:
    default = policy.get("default_days")
    per_item = []
    for it in items:
        days, note = default, None
        name, cat = it.get("name", "").lower(), it.get("category", "other")
        for ex in policy.get("exceptions", []):
            keys = [k.lower() for k in ex.get("match", [])]
            if cat.lower() in keys or any(k in name for k in keys):
                days, note = ex.get("days"), ex.get("note")
                break
        deadline = (purchase + timedelta(days=days)).isoformat() if days else None
        per_item.append({"name": it.get("name"), "category": cat, "days": days,
                         "deadline": deadline, "note": note})
    dl = [p["deadline"] for p in per_item if p["deadline"]]
    if not dl and default:  # no readable line items on the receipt
        dl = [(purchase + timedelta(days=default)).isoformat()]
    deadline = min(dl) if dl else None
    if deadline:
        status = "ok"
    elif default is None:
        status = "no_limit" if policy.get("no_time_limit") else "unknown"
    else:
        status = "non_returnable"
    return {"deadline": deadline, "status": status, "items": per_item}


def days_left(deadline):
    return (date.fromisoformat(deadline) - date.today()).days if deadline else None


class ReceiptIn(BaseModel):
    store: str = Field(min_length=1, max_length=120)
    purchase_date: date
    country: str | None = Field(None, max_length=2)
    total: float | None = None
    currency: str | None = Field(None, max_length=8)
    items: list[dict] = Field(default=[], max_length=60)


class ExceptionIn(BaseModel):
    match: list[str] = Field(max_length=20)
    days: int | None = Field(None, ge=0, le=730)
    note: str | None = Field(None, max_length=300)


class PolicyIn(BaseModel):
    default_days: int | None = Field(None, ge=0, le=730)
    no_time_limit: bool = False
    conditions: str | None = Field(None, max_length=500)
    exceptions: list[ExceptionIn] = Field(default=[], max_length=30)


class ReportIn(BaseModel):
    receipt_id: int | None = None
    kind: Literal["wrong_store", "wrong_date", "wrong_policy", "wrong_deadline", "bug", "other"]
    message: str = Field(min_length=3, max_length=1000)
    contact: str | None = Field(None, max_length=200)


def serialize(r) -> dict:
    result, policy = json.loads(r["result"]), json.loads(r["policy"])
    return {"id": r["id"], "store": r["store"], "purchase_date": r["purchase_date"],
            "total": r["total"], "currency": r["currency"], "policy": policy,
            "deadline": result["deadline"], "status": result["status"],
            "items": result["items"], "days_left": days_left(result["deadline"])}


def get_row(rid: int, client_id: str):
    with db() as c:
        row = c.execute("SELECT * FROM receipts WHERE id=? AND client_id=?", (rid, client_id)).fetchone()
    if not row:
        raise HTTPException(404, "Receipt not found")
    return row


def store_policy(rid: int, row, policy: dict) -> dict:
    result = compute(date.fromisoformat(row["purchase_date"]), policy, json.loads(row["items"]))
    with db() as c:
        c.execute("UPDATE receipts SET policy=?, result=? WHERE id=?",
                  (json.dumps(policy), json.dumps(result), rid))
        new = c.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
    return serialize(new)


@app.post("/api/receipts")
def create_receipt(request: Request, body: ReceiptIn, client_id: str = Depends(cid)):
    throttle(request, client_id, "policy", per_client=30, per_ip=60)
    if body.purchase_date > date.today():
        raise HTTPException(422, "The purchase date cannot be in the future.")
    with db() as c:
        if c.execute("SELECT COUNT(*) FROM receipts WHERE client_id=?", (client_id,)).fetchone()[0] >= MAX_RECEIPTS_PER_USER:
            raise HTTPException(409, "You've reached the receipt limit. Delete some old receipts first.")
    try:
        policy = lookup_policy(body.store, body.country or "", body.items)
    except Exception as e:
        # Fallback mode: still save the receipt; the user can enter the policy by hand
        policy = {"default_days": None, "exceptions": [], "confidence": "unverified",
                  "lookup_error": describe(e)}
    result = compute(body.purchase_date, policy, body.items)
    with db() as c:
        cur = c.execute(
            "INSERT INTO receipts(store,purchase_date,country,total,currency,items,policy,result,created_at,client_id)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (body.store, body.purchase_date.isoformat(), body.country, body.total, body.currency,
             json.dumps(body.items), json.dumps(policy), json.dumps(result),
             datetime.utcnow().isoformat(), client_id))
        row = c.execute("SELECT * FROM receipts WHERE id=?", (cur.lastrowid,)).fetchone()
    return serialize(row)


@app.put("/api/receipts/{rid}/policy")
def set_policy(rid: int, body: PolicyIn, client_id: str = Depends(cid)):
    """Manual policy entry/edit. Marked confidence='manual' so the UI never presents it as verified."""
    row = get_row(rid, client_id)
    old = json.loads(row["policy"])
    policy = {"default_days": body.default_days, "no_time_limit": body.no_time_limit,
              "counted_from": "purchase",
              "exceptions": [{**e.model_dump(), "match": [m.strip().lower() for m in e.match if m.strip()]}
                             for e in body.exceptions],
              "member_note": old.get("member_note"), "conditions": body.conditions,
              "source_url": old.get("source_url"), "confidence": "manual",
              "verified_at": date.today().isoformat()}
    return store_policy(rid, row, policy)


@app.post("/api/receipts/{rid}/recheck")
def recheck(request: Request, rid: int, client_id: str = Depends(cid)):
    """Retry the official lookup (e.g. after the API quota resets)."""
    throttle(request, client_id, "policy", per_client=30, per_ip=60)
    row = get_row(rid, client_id)
    old = json.loads(row["policy"])
    try:
        policy = lookup_policy(row["store"], row["country"] or "", json.loads(row["items"]))
    except Exception as e:
        raise HTTPException(502, f"Could not look up the policy: {describe(e)}")
    if old.get("confidence") == "manual" and policy.get("confidence") != "high":
        raise HTTPException(409, "Couldn't verify an official policy, so your entered policy was kept.")
    return store_policy(rid, row, policy)


class LookupIn(BaseModel):
    store: str = Field(min_length=2, max_length=80)
    country: str | None = Field(None, max_length=2)


@app.post("/api/policy/lookup")
def policy_lookup(request: Request, body: LookupIn, client_id: str = Depends(cid)):
    """Look up a store's return policy without a receipt. Nothing is saved except the shared policy cache."""
    throttle(request, client_id, "policy", per_client=30, per_ip=60)
    country = (body.country or "").upper()
    try:
        policy = lookup_policy(body.store, country, [])
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(502, f"Could not look up the policy: {describe(e)}")
    return {"store": clean_store(body.store), "country": country, "policy": policy}


@app.get("/api/receipts")
def list_receipts(client_id: str = Depends(cid)):
    with db() as c:
        rows = c.execute("SELECT * FROM receipts WHERE client_id=?", (client_id,)).fetchall()
    out = [serialize(r) for r in rows]
    # soonest deadline first; receipts without a deadline go last
    return sorted(out, key=lambda r: (r["days_left"] is None, r["days_left"] if r["days_left"] is not None else 0))


@app.delete("/api/receipts/{rid}")
def delete_receipt(rid: int, client_id: str = Depends(cid)):
    with db() as c:
        c.execute("DELETE FROM receipts WHERE id=? AND client_id=?", (rid, client_id))
    return {"ok": True}


# ---------- 4. Reminders: calendar (.ics) export, alerts 7, 3 and 1 days before ----------
def ics_safe(text: str) -> str:
    return re.sub(r"[\r\n,;\\]", " ", text or "")[:100]


@app.get("/api/receipts/{rid}/ics")
def ics(rid: int, client_id: str = Depends(cid)):
    r = serialize(get_row(rid, client_id))
    if not r["deadline"]:
        raise HTTPException(409, "This receipt has no return deadline.")
    d, store = date.fromisoformat(r["deadline"]), ics_safe(r["store"])
    alarms = "".join(
        f"BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:{n} day(s) left to return your {store} purchase\r\nTRIGGER:-P{n}D\r\nEND:VALARM\r\n"
        for n in (7, 3, 1))
    body = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ReturnGuard//EN\r\nBEGIN:VEVENT\r\n"
            f"UID:returnguard-{rid}@local\r\nDTSTAMP:{datetime.utcnow():%Y%m%dT%H%M%SZ}\r\n"
            f"DTSTART;VALUE=DATE:{d:%Y%m%d}\r\nDTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}\r\n"
            f"SUMMARY:Return deadline - {store}\r\n"
            "DESCRIPTION:Estimated deadline. Please confirm with the store before returning.\r\n"
            f"{alarms}END:VEVENT\r\nEND:VCALENDAR\r\n")
    return Response(body, media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="return-{rid}.ics"'})


# ---------- 5. Error reports, data export/deletion, admin ----------
@app.post("/api/reports")
def create_report(request: Request, body: ReportIn, client_id: str = Depends(cid)):
    """User reports a wrong store/date/policy/deadline or a bug. A snapshot of the receipt's
    extracted data (never the photo) is attached so the problem can be reproduced."""
    throttle(request, client_id, "report", per_client=10, per_ip=30)
    snapshot = None
    if body.receipt_id is not None:
        r = serialize(get_row(body.receipt_id, client_id))
        snapshot = json.dumps({k: r[k] for k in ("store", "purchase_date", "policy", "deadline", "status", "items")})
    with db() as c:
        c.execute("INSERT INTO reports(created_at,client_id,receipt_id,kind,message,contact,snapshot) VALUES(?,?,?,?,?,?,?)",
                  (datetime.utcnow().isoformat(), client_id, body.receipt_id, body.kind,
                   body.message.strip(), (body.contact or "").strip() or None, snapshot))
    return {"ok": True}


@app.get("/api/me/export")
def export_me(client_id: str = Depends(cid)):
    with db() as c:
        receipts = [serialize(r) for r in c.execute("SELECT * FROM receipts WHERE client_id=?", (client_id,))]
        reports = [dict(r) for r in c.execute(
            "SELECT created_at,receipt_id,kind,message,contact FROM reports WHERE client_id=?", (client_id,))]
    return Response(json.dumps({"receipts": receipts, "reports": reports}, indent=2),
                    media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="returnguard-data.json"'})


@app.delete("/api/me")
def delete_me(client_id: str = Depends(cid)):
    """Erase everything stored for this browser: receipts and error reports."""
    with db() as c:
        c.execute("DELETE FROM receipts WHERE client_id=?", (client_id,))
        c.execute("DELETE FROM reports WHERE client_id=?", (client_id,))
    return {"ok": True}


@app.get("/api/admin/reports")
def admin_reports(x_admin_token: str | None = Header(None)):
    if not ADMIN_TOKEN or not x_admin_token or not secrets.compare_digest(x_admin_token, ADMIN_TOKEN):
        raise HTTPException(404, "Not found")
    with db() as c:
        rows = c.execute("SELECT id,created_at,receipt_id,kind,message,contact,snapshot FROM reports "
                         "ORDER BY id DESC LIMIT 200").fetchall()
    return [{**dict(r), "snapshot": json.loads(r["snapshot"]) if r["snapshot"] else None} for r in rows]


@app.get("/api/health")
def health():
    return {"ok": True}


# ---------- SEO: per-page <head>, robots.txt, sitemap.xml ----------
SEO_PAGES = {
    "/": ("ReturnGuard – Return Deadline Tracker for Your Receipts",
          "Snap a receipt and see how long you have to return an item. ReturnGuard reads the date and store, "
          "checks the store's return policy and reminds you in time."),
    "/disclaimer": ("Disclaimer – ReturnGuard",
                    "ReturnGuard gives estimated return deadlines only. Read what the estimates can and cannot tell you."),
    "/terms": ("Terms of Use – ReturnGuard", "The terms for using ReturnGuard."),
    "/privacy": ("Privacy Policy – ReturnGuard",
                 "What ReturnGuard collects from your receipts, who processes it and how to delete it."),
}


def seo_head(path: str) -> str:
    title, desc = SEO_PAGES[path]
    e = htmllib.escape
    tags = [
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(desc)}" />',
        '<meta name="robots" content="index,follow,max-image-preview:large" />',
        '<meta property="og:type" content="website" />',
        '<meta property="og:site_name" content="ReturnGuard" />',
        f'<meta property="og:title" content="{e(title)}" />',
        f'<meta property="og:description" content="{e(desc)}" />',
        '<meta name="twitter:card" content="summary_large_image" />',
        f'<meta name="twitter:title" content="{e(title)}" />',
        f'<meta name="twitter:description" content="{e(desc)}" />',
    ]
    if SITE_URL:
        url = SITE_URL + ("" if path == "/" else path)
        tags += [f'<link rel="canonical" href="{e(url)}" />', f'<meta property="og:url" content="{e(url)}" />',
                 f'<meta property="og:image" content="{e(SITE_URL)}/og-image.png" />',
                 f'<meta name="twitter:image" content="{e(SITE_URL)}/og-image.png" />']
        if path == "/":
            ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": "ReturnGuard",
                  "url": SITE_URL, "description": desc, "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Any (web browser)"}
            tags.append('<script type="application/ld+json">' + json.dumps(ld).replace("</", "<\\/") + "</script>")
    return "\n    ".join(tags)


def make_page(path: str):
    def page():
        f = STATIC_DIR / "index.html"
        if not f.is_file():
            raise HTTPException(404, "Frontend not built")
        doc = f.read_text(encoding="utf-8")
        doc = re.sub(r"<title>.*?</title>", "", doc, flags=re.S)
        doc = re.sub(r'<meta name="description"[^>]*>', "", doc)
        doc = doc.replace("</head>", "    " + seo_head(path) + "\n  </head>", 1)
        return HTMLResponse(doc, headers={"Cache-Control": "no-cache"})
    return page


for _path in SEO_PAGES:  # served by the app so each URL gets its own title/description/canonical
    app.add_api_route(_path, make_page(_path), methods=["GET"], include_in_schema=False)


@app.get("/robots.txt", include_in_schema=False)
def robots():
    lines = ["User-agent: *", "Allow: /", "Disallow: /api/"]
    if SITE_URL:
        lines.append(f"Sitemap: {SITE_URL}/sitemap.xml")
    return PlainTextResponse("\n".join(lines) + "\n")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap():
    if not SITE_URL:
        raise HTTPException(404, "SITE_URL is not set")
    urls = "".join(f"<url><loc>{htmllib.escape(SITE_URL + ('' if p == '/' else p))}</loc></url>" for p in SEO_PAGES)
    return Response('<?xml version="1.0" encoding="UTF-8"?>'
                    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
                    media_type="application/xml")


# Serve the built frontend (npm run build) from the same server; must stay last.
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="web")
