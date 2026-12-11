# ReturnGuard

Photograph a receipt → read the purchase date and store → look up the store's official return policy (with product exceptions) → calculate the deadline → remind you before it expires.

## Run locally
```bash
# backend
cd backend
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                              # macOS/Linux: cp ...; then fill in the keys
python -m uvicorn main:app --reload --port 8000

# frontend (second terminal)
cd frontend
copy .env.example .env                              # fill in operator name / email / jurisdiction
npm install
npm run dev                                         # http://localhost:5173
```

## What's in it
- Scan (Gemini) → policy lookup (Tavily search + Gemini extraction, or Gemini Google Search) → per-item deadlines.
- Fallback mode: if lookup fails, enter the policy yourself (labeled "Entered by you · not verified").
- Policy panel next to every result: window, exceptions, conditions, source link, check date.
- Reminders: `.ics` calendar file (7/3/1 days before) + browser notifications.
- **Public-release features:** per-browser data isolation (anonymous ID), rate limits, daily AI-call cap, first-visit consent, Disclaimer / Terms / Privacy pages, "Report a problem" (stored with a snapshot of the receipt data), export-my-data, delete-my-data, security headers.

## Reading error reports
Set `ADMIN_TOKEN` in `backend/.env` (a long random string), then:
```bash
curl -H "X-Admin-Token: YOUR_TOKEN" https://your-site/api/admin/reports
```

## Deploy (one container: API + built frontend)
```bash
docker build -t returnguard \
  --build-arg VITE_OPERATOR_NAME="Your Name" \
  --build-arg VITE_CONTACT_EMAIL="you@yourdomain.com" \
  --build-arg VITE_JURISDICTION="Ontario, Canada" .
docker run -p 8000:8000 -v rg-data:/data --env-file backend/.env returnguard
```
Most container hosts (Render, Fly.io, Railway, a VPS with Caddy/nginx) work. You need: HTTPS (camera/notifications need it), a **persistent volume at `/data`** (SQLite), and the env vars from `backend/.env.example`.

## Before you go public: checklist
1. **Fill in the operator details** (`VITE_*` values above). The legal pages show `[placeholders]` until you do.
2. **Have the Terms, Privacy and Disclaimer reviewed by a lawyer** for the places you operate and your users live. They are starting templates, not legal advice.
3. **Check your AI providers' data terms.** Receipt photos go to Google Gemini. Free/unpaid API tiers may allow the provider to use submitted content to improve its products (verify Google's current terms); for a public app with other people's receipts, use a paid tier/project and update `Privacy` to match what you actually use.
4. **Set limits that fit your budget:** `DAILY_AI_CAP`, and add a spending cap in Google Cloud and Tavily.
5. Set `TRUST_PROXY=1` behind a proxy, `ALLOWED_ORIGINS` if the frontend is on another domain, and `ADMIN_TOKEN`.
6. Back up the `/data` volume. Test the whole flow on a phone over HTTPS.

## Known limitations
- No accounts: the anonymous ID lives in one browser. Clearing site data or switching device loses access to saved receipts. Add real login (e.g. email magic link) if you want sync.
- Reminders only fire while the app is open or via the calendar file. Closed-app reminders need a scheduler + email/push.
- Policy lookup is only as good as the store's public web page; deadlines are estimates and the UI says so everywhere.
