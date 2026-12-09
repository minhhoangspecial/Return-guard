ReturnGuard

Photograph a receipt → read the purchase date and store → look up the store's official return policy (including product-specific exceptions) → calculate the deadline → remind you before it expires.

Run the backend
bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env ; then add GEMINI_API_KEY
python -m uvicorn main:app --reload --port 8000
Run the frontend
bash
cd frontend
npm install
npm run dev                     # http://localhost:5173 (proxies /api to :8000)
How it works
POST /api/scan: Gemini reads the photo and returns store, date, country and line items (unreadable fields are left empty, never guessed).
POST /api/receipts: looks up the store's official policy with Gemini's Google Search grounding, caches it for 30 days with the check date and source link, then computes the deadline per item (exceptions override the default) and uses the earliest one. If Gemini returns no search sources, the result is marked low confidence.
Reminders: a .ics calendar file (alerts 7, 3 and 1 days before) plus browser notifications while the app is open.
Limitations and next steps
Deadlines are estimates: policies vary by membership tier, region and season (e.g. holiday extensions). The app always shows the source and check date.
No login yet, so all receipts share one database. Add authentication before deploying.
Reminders while the app is closed: add APScheduler plus email or push (FCM). Warranties: add a warranty_months column and reuse the lookup flow.
Settings in backend/.env: GEMINI_API_KEY, GEMINI_MODEL, optional GEMINI_FALLBACK_MODELS.
