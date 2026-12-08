"""ReturnGuard API: đọc hóa đơn -> tra chính sách đổi trả -> tính hạn -> nhắc nhở."""
import json, os, sqlite3, time
from datetime import date, datetime, timedelta

from google import genai
from google.genai import errors, types
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

load_dotenv()
if not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError("Thiếu GEMINI_API_KEY. Tạo file backend/.env và điền key lấy từ Google AI Studio.")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACKS = [m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip()]


def generate(contents, config=None):
    """Gọi Gemini, tự thử lại khi quá tải (429/500/503), rồi thử model dự phòng nếu có."""
    last = None
    for model in [MODEL, *FALLBACKS]:
        for delay in (0, 2, 5, 10):
            time.sleep(delay)
            try:
                return client.models.generate_content(model=model, contents=contents, config=config)
            except errors.APIError as e:
                last = e
                if e.code not in (429, 500, 503):
                    raise
    raise last
DB = os.getenv("DB_PATH", "returnguard.db")
POLICY_TTL_DAYS = 30  # sau số ngày này, chính sách được tra lại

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
        raise ValueError("Không có JSON trong phản hồi")
    return json.loads(text[a:b + 1])


# ---------- 1. Đọc hóa đơn ----------
SCAN_PROMPT = """Đọc ảnh hóa đơn này. Chỉ trả về JSON, không giải thích, theo mẫu:
{"store": "tên cửa hàng như in trên hóa đơn hoặc null",
 "country": "mã quốc gia ISO 2 chữ cái, suy từ địa chỉ/tiền tệ/ngôn ngữ, hoặc null",
 "purchase_date": "YYYY-MM-DD hoặc null",
 "date_ambiguous": true nếu ngày có thể hiểu theo cả dd/mm và mm/dd,
 "total": số hoặc null, "currency": "USD/VND/... hoặc null",
 "items": [{"name": "...", "category": "electronics|appliance|clothing|grocery|software|furniture|beauty|other"}]}
Không đoán: nếu không đọc được trường nào thì để null. Ngày mua là ngày giao dịch, không phải ngày in lại hoặc ngày hết hạn thẻ."""


@app.post("/api/scan")
def scan(file: UploadFile = File(...)):
    if file.content_type not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
        raise HTTPException(415, "Chỉ hỗ trợ ảnh JPG, PNG, WebP hoặc GIF.")
    data = file.file.read()
    if len(data) > 5_000_000:
        raise HTTPException(413, "Ảnh quá lớn (tối đa 5 MB).")
    try:
        resp = generate(
            contents=[types.Part.from_bytes(data=data, mime_type=file.content_type), SCAN_PROMPT],
            config=types.GenerateContentConfig(response_mime_type="application/json"))
        return parse_json(resp.text or "")
    except Exception as e:
        raise HTTPException(502, f"Không đọc được hóa đơn: {e}")


# ---------- 2. Tra chính sách đổi trả (nguồn chính thức, có cache) ----------
POLICY_PROMPT = """Tìm chính sách đổi trả CHÍNH THỨC hiện hành của cửa hàng "{store}" tại quốc gia {country}.
Chỉ dùng trang chính thức của cửa hàng (không dùng diễn đàn, blog, trang tổng hợp).
Hóa đơn có các mặt hàng thuộc nhóm: {cats}. Hãy tìm cả NGOẠI LỆ theo sản phẩm
(vd: điện tử, đồ gia dụng lớn, phần mềm mở seal, hàng thanh lý, đồ ăn) và ưu đãi theo hạng thành viên.
Chỉ trả về JSON:
{{"default_days": số ngày đổi trả tiêu chuẩn hoặc null nếu không tìm thấy,
 "counted_from": "purchase" hoặc "delivery",
 "exceptions": [{{"match": ["từ khóa hoặc nhóm hàng"], "days": số ngày, 0 nếu không được đổi trả, null nếu không rõ, "note": "ngắn gọn"}}],
 "member_note": "ưu đãi theo hạng thành viên nếu có, hoặc null",
 "conditions": "điều kiện chính (còn nguyên hộp, có hóa đơn...)",
 "source_url": "URL trang chính sách đã dùng",
 "confidence": "high nếu đọc trực tiếp từ trang chính thức, low nếu không chắc"}}
Nếu không tìm được trang chính thức, trả default_days null và confidence low. Không bịa số."""


def lookup_policy(store: str, country: str, items: list) -> dict:
    key = f"{store.strip().lower()}|{(country or '').upper()}"
    with db() as c:
        row = c.execute("SELECT * FROM policy_cache WHERE key=?", (key,)).fetchone()
    if row:
        age = (datetime.utcnow() - datetime.fromisoformat(row["verified_at"])).days
        cached = json.loads(row["data"])
        if age < POLICY_TTL_DAYS and cached.get("confidence") == "high":
            cached["verified_at"] = row["verified_at"][:10]
            return cached
    cats = ", ".join(sorted({i.get("category", "other") for i in items})) or "other"
    resp = generate(
        contents=POLICY_PROMPT.format(store=store, country=country or "không rõ", cats=cats),
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]))
    try:
        policy = parse_json(resp.text or "")
    except Exception:
        policy = {"default_days": None, "exceptions": [], "confidence": "low", "source_url": None}
    # Nếu Gemini không thực sự tìm trên web (không có nguồn grounding) thì không tin kết quả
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


# ---------- 3. Tính hạn từng sản phẩm ----------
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
    if not dl and default:  # hóa đơn không có dòng hàng đọc được
        dl = [(purchase + timedelta(days=default)).isoformat()]
    deadline = min(dl) if dl else None
    if not deadline:
        status = "unknown" if default is None else "non_returnable"
    else:
        status = "ok"
    return {"deadline": deadline, "status": status, "items": per_item}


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
        raise HTTPException(422, "Ngày mua không thể ở tương lai.")
    try:
        policy = lookup_policy(body.store, body.country or "", body.items)
    except Exception as e:
        raise HTTPException(502, f"Không tra được chính sách: {e}")
    result = compute(body.purchase_date, policy, body.items)
    with db() as c:
        cur = c.execute(
            "INSERT INTO receipts(store,purchase_date,country,total,currency,items,policy,result,created_at)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (body.store, body.purchase_date.isoformat(), body.country, body.total, body.currency,
             json.dumps(body.items), json.dumps(policy), json.dumps(result), datetime.utcnow().isoformat()))
        row = c.execute("SELECT * FROM receipts WHERE id=?", (cur.lastrowid,)).fetchone()
    return serialize(row)


@app.get("/api/receipts")
def list_receipts():
    with db() as c:
        rows = c.execute("SELECT * FROM receipts").fetchall()
    out = [serialize(r) for r in rows]
    # hạn gần nhất lên đầu; hóa đơn không có hạn xuống cuối
    return sorted(out, key=lambda r: (r["days_left"] is None, r["days_left"] if r["days_left"] is not None else 0))


@app.delete("/api/receipts/{rid}")
def delete_receipt(rid: int):
    with db() as c:
        c.execute("DELETE FROM receipts WHERE id=?", (rid,))
    return {"ok": True}


# ---------- 4. Nhắc nhở: xuất lịch .ics (báo trước 7, 3, 1 ngày) ----------
@app.get("/api/receipts/{rid}/ics")
def ics(rid: int):
    with db() as c:
        row = c.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
    if not row:
        raise HTTPException(404, "Không tìm thấy hóa đơn")
    r = serialize(row)
    if not r["deadline"]:
        raise HTTPException(409, "Hóa đơn này chưa có hạn đổi trả.")
    d = date.fromisoformat(r["deadline"])
    alarms = "".join(
        f"BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:Còn {n} ngày để trả hàng {r['store']}\r\nTRIGGER:-P{n}D\r\nEND:VALARM\r\n"
        for n in (7, 3, 1))
    body = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ReturnGuard//VI\r\nBEGIN:VEVENT\r\n"
            f"UID:returnguard-{rid}@local\r\nDTSTAMP:{datetime.utcnow():%Y%m%dT%H%M%SZ}\r\n"
            f"DTSTART;VALUE=DATE:{d:%Y%m%d}\r\nDTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}\r\n"
            f"SUMMARY:Hạn cuối trả hàng - {r['store']}\r\n"
            f"DESCRIPTION:Hạn dự kiến. Hãy xác nhận lại với cửa hàng trước khi đi trả.\r\n"
            f"{alarms}END:VEVENT\r\nEND:VCALENDAR\r\n")
    return Response(body, media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="return-{rid}.ics"'})
