"""ReturnGuard API: read receipt -> look up return policy -> compute deadline -> remind."""
import json, os, re, sqlite3, time
from urllib.parse import urlparse
from datetime import date, datetime, timedelta

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field

load_dotenv()
if not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError("Missing GEMINI_API_KEY. Create backend/.env and add a key from Google AI Studio.")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACKS = [m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip()]
TAVILY_KEY = os.getenv("TAVILY_API_KEY")  # optional: free web search, avoids Gemini's paid Google Search tool
DB = os.getenv("DB_PATH", "returnguard.db")
POLICY_TTL_DAYS = 30  # re-check a store's policy after this many days


def generate(contents, config=None):
    """Call Gemini, retrying on overload (429/500/503), then trying fallback models if set."""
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


app = FastAPI(title="ReturnGuard")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


with db() as c:
    c.execute("""CREATE TABLE IF NOT EXISTS receipts(
        id INTEGER PRIMARY KEY AUTOINCREMENT, store TEXT, purchase_date TEXT,
        country TEXT, total REAL, currency TEXT, items TEXT, policy TEXT,
        result TEXT, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS policy_cache(
        key TEXT PRIMARY KEY, data TEXT, verified_at TEXT)""")


def parse_json(text: str) -> dict:
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < 0:
        raise ValueError("No JSON found in the response")
    return json.loads(text[a:b + 1])


# ---------- 1. Read the receipt ----------
SCAN_PROMPT = """Read this receipt image. Return JSON only, no explanation, in this shape:
{"store": "store name as printed on the receipt, or null",
 "country": "ISO 2-letter country code inferred from address/currency/language, or null",
 "purchase_date": "YYYY-MM-DD or null",
 "date_ambiguous": true if the date could be read as both dd/mm and mm/dd,
 "total": number or null, "currency": "USD/CAD/EUR/... or null",
 "items": [{"name": "...", "category": "electronics|appliance|clothing|grocery|software|furniture|beauty|other"}]}
Do not guess: if a field cannot be read, use null. The purchase date is the transaction date,
not a reprint date or a card expiry date. Use the country to decide date order when possible."""


@app.post("/api/scan")
def scan(file: UploadFile = File(...)):
    if file.content_type not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
        raise HTTPException(415, "Only JPG, PNG, WebP or GIF images are supported.")
    data = file.file.read()
    if len(data) > 5_000_000:
        raise HTTPException(413, "Image is too large (max 5 MB).")
    try:
        resp = generate(
            contents=[types.Part.from_bytes(data=data, mime_type=file.content_type), SCAN_PROMPT],
            config=types.GenerateContentConfig(response_mime_type="application/json"))
        return parse_json(resp.text or "")
    except Exception as e:
        raise HTTPException(502, f"Could not read the receipt: {e}")


# ---------- 2. Look up the return policy (official sources, cached) ----------
POLICY_PROMPT = """Find the CURRENT OFFICIAL return policy of the store "{store}" in country {country}.
Use only the store's official pages (no forums, blogs, or aggregator sites).
The receipt contains items in these categories: {cats}. Also look for PRODUCT-SPECIFIC EXCEPTIONS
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


STOP_WORDS = {"the", "inc", "llc", "store", "stores", "wholesale", "co", "company"}

EXTRACT_PROMPT = """You are reading return-policy pages of the store "__STORE__" (country: __COUNTRY__).
The receipt has items in these categories: __CATS__.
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
                text = (x.get("raw_content") or x.get("content") or "")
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
    if not pages:
        raise RuntimeError("No official policy page found for this store")
    cats = ", ".join(sorted({i.get("category", "other") for i in items})) or "other"
    prompt = (EXTRACT_PROMPT.replace("__STORE__", store).replace("__COUNTRY__", country or "unknown")
              .replace("__CATS__", cats)
              .replace("__PAGES__", "\n\n".join(f"URL: {p['url']}\n{p['text']}" for p in pages)))
    resp = generate(contents=prompt, config=types.GenerateContentConfig(response_mime_type="application/json"))
    policy = parse_json(resp.text or "")
    if policy.get("source_url") not in {p["url"] for p in pages}:
        policy["source_url"], policy["confidence"] = None, "low"
    return policy


def lookup_policy(store: str, country: str, items: list) -> dict:
    key = f"v2|{store.strip().lower()}|{(country or '').upper()}"
    with db() as c:
        row = c.execute("SELECT * FROM policy_cache WHERE key=?", (key,)).fetchone()
    if row:
        age = (datetime.utcnow() - datetime.fromisoformat(row["verified_at"])).days
        cached = json.loads(row["data"])
        if age < POLICY_TTL_DAYS and cached.get("confidence") == "high":
            cached["verified_at"] = row["verified_at"][:10]
            return cached
    if TAVILY_KEY:
        policy = lookup_policy_tavily(store, country, items)
        now = datetime.utcnow().isoformat()
        with db() as c:
            c.execute("INSERT OR REPLACE INTO policy_cache VALUES(?,?,?)", (key, json.dumps(policy), now))
        policy["verified_at"] = now[:10]
        return policy
    cats = ", ".join(sorted({i.get("category", "other") for i in items})) or "other"
    resp = generate(
        contents=POLICY_PROMPT.format(store=store, country=country or "unknown", cats=cats),
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]))
    try:
        policy = parse_json(resp.text or "")
    except Exception:
        policy = {"default_days": None, "exceptions": [], "confidence": "low", "source_url": None}
    # If Gemini did not actually search the web (no grounding sources), do not trust the result
    try:
        grounded = bool(resp.candidates[0].grounding_metadata.grounding_chunks)
    except Exception:
        grounded = False
    if not grounded:
        policy["confidence"] = "low"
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
        # e.g. stores whose standard policy has no time limit (only some categories have deadlines)
        status = "no_limit" if policy.get("no_time_limit") else "unknown"
    else:
        status = "non_returnable"
    return {"deadline": deadline, "status": status, "items": per_item}


def describe(e) -> str:
    """Short, user-visible reason for a failed Gemini call (also logged on the server)."""
    print(f"[gemini error] {type(e).__name__}: {e}")
    code = getattr(e, "code", None) or getattr(getattr(e, "response", None), "status_code", None)
    status = getattr(e, "status", None) or ""
    msg = (getattr(e, "message", None) or str(e)).replace("\n", " ")[:220]
    return f"{code or 'error'} {status}: {msg}".strip()


def days_left(deadline):
    return (date.fromisoformat(deadline) - date.today()).days if deadline else None


class ReceiptIn(BaseModel):
    store: str
    purchase_date: date
    country: str | None = None
    total: float | None = None
    currency: str | None = None
    items: list[dict] = []


def serialize(r) -> dict:
    result, policy = json.loads(r["result"]), json.loads(r["policy"])
    return {"id": r["id"], "store": r["store"], "purchase_date": r["purchase_date"],
            "total": r["total"], "currency": r["currency"], "policy": policy,
            "deadline": result["deadline"], "status": result["status"],
            "items": result["items"], "days_left": days_left(result["deadline"])}


@app.post("/api/receipts")
def create_receipt(body: ReceiptIn):
    if body.purchase_date > date.today():
        raise HTTPException(422, "The purchase date cannot be in the future.")
    try:
        policy = lookup_policy(body.store, body.country or "", body.items)
    except Exception as e:
        # Fallback mode: still save the receipt; the user can enter the policy by hand
        policy = {"default_days": None, "exceptions": [], "confidence": "unverified",
                  "lookup_error": describe(e)}
    result = compute(body.purchase_date, policy, body.items)
    with db() as c:
        cur = c.execute(
            "INSERT INTO receipts(store,purchase_date,country,total,currency,items,policy,result,created_at)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (body.store, body.purchase_date.isoformat(), body.country, body.total, body.currency,
             json.dumps(body.items), json.dumps(policy), json.dumps(result), datetime.utcnow().isoformat()))
        row = c.execute("SELECT * FROM receipts WHERE id=?", (cur.lastrowid,)).fetchone()
    return serialize(row)


class ExceptionIn(BaseModel):
    match: list[str]
    days: int | None = Field(None, ge=0, le=730)
    note: str | None = None


class PolicyIn(BaseModel):
    default_days: int | None = Field(None, ge=0, le=730)
    no_time_limit: bool = False
    conditions: str | None = None
    exceptions: list[ExceptionIn] = []


def get_row(rid: int):
    with db() as c:
        row = c.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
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


@app.put("/api/receipts/{rid}/policy")
def set_policy(rid: int, body: PolicyIn):
    """Manual policy entry/edit. Marked confidence='manual' so the UI never presents it as verified."""
    row = get_row(rid)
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
def recheck(rid: int):
    """Retry the official lookup (e.g. after the API quota resets)."""
    row = get_row(rid)
    old = json.loads(row["policy"])
    try:
        policy = lookup_policy(row["store"], row["country"] or "", json.loads(row["items"]))
    except Exception as e:
        raise HTTPException(502, f"Could not look up the policy: {describe(e)}")
    if old.get("confidence") == "manual" and policy.get("confidence") != "high":
        raise HTTPException(409, "Couldn't verify an official policy, so your entered policy was kept.")
    return store_policy(rid, row, policy)


@app.get("/api/receipts")
def list_receipts():
    with db() as c:
        rows = c.execute("SELECT * FROM receipts").fetchall()
    out = [serialize(r) for r in rows]
    # soonest deadline first; receipts without a deadline go last
    return sorted(out, key=lambda r: (r["days_left"] is None, r["days_left"] if r["days_left"] is not None else 0))


@app.delete("/api/receipts/{rid}")
def delete_receipt(rid: int):
    with db() as c:
        c.execute("DELETE FROM receipts WHERE id=?", (rid,))
    return {"ok": True}


# ---------- 4. Reminders: calendar (.ics) export, alerts 7, 3 and 1 days before ----------
@app.get("/api/receipts/{rid}/ics")
def ics(rid: int):
    with db() as c:
        row = c.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
    if not row:
        raise HTTPException(404, "Receipt not found")
    r = serialize(row)
    if not r["deadline"]:
        raise HTTPException(409, "This receipt has no return deadline.")
    d = date.fromisoformat(r["deadline"])
    alarms = "".join(
        f"BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:{n} day(s) left to return your {r['store']} purchase\r\nTRIGGER:-P{n}D\r\nEND:VALARM\r\n"
        for n in (7, 3, 1))
    body = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ReturnGuard//EN\r\nBEGIN:VEVENT\r\n"
            f"UID:returnguard-{rid}@local\r\nDTSTAMP:{datetime.utcnow():%Y%m%dT%H%M%SZ}\r\n"
            f"DTSTART;VALUE=DATE:{d:%Y%m%d}\r\nDTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}\r\n"
            f"SUMMARY:Return deadline - {r['store']}\r\n"
            "DESCRIPTION:Estimated deadline. Please confirm with the store before returning.\r\n"
            f"{alarms}END:VEVENT\r\nEND:VCALENDAR\r\n")
    return Response(body, media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="return-{rid}.ics"'})
