"""Unit and API tests for the modular DoReturn backend."""
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.clients.gemini_client import GroundedResponse, reset_gemini_client
from app.core import config
from app.core.config import MAX_CONTENT_LENGTH, MAX_UPLOAD_BYTES, POLICY_TTL_DAYS
from app.core.errors import describe_external_error
from app.core.rate_limit import rate_limiter
from app.db.database import init_db
from app.factory import create_app
from app.repositories import policy_cache_repo
from app.services import calendar_service, deadline_service, policy_service, seo_service
from app.utils.json_utils import extract_json_object
from app.utils.text import clean_store_name, sanitize_ics_text

VALID_CLIENT_ID = "11111111-2222-3333-4444-555555555555"
OTHER_CLIENT_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


def make_test_settings(tmp_dir: str, **overrides) -> config.Settings:
    defaults = {
        "gemini_api_key": "test-key",
        "gemini_model": "gemini-3.5-flash-lite",
        "gemini_fallback_models": (),
        "tavily_api_key": None,
        "db_path": str(Path(tmp_dir) / "test.db"),
        "admin_token": "secret-admin-token",
        "allowed_origins": ("http://localhost:5173",),
        "daily_ai_cap": 100,
        "trust_proxy": False,
        "site_url": "https://doreturn.example",
        "static_dir": Path(tmp_dir) / "nonexistent_dist",
    }
    defaults.update(overrides)
    return config.Settings(**defaults)


class UtilityAndDomainTests(unittest.TestCase):
    def test_extract_json_object_from_fenced_text(self):
        raw = '```json\n{"store": "Target", "default_days": 90}\n```'
        self.assertEqual(extract_json_object(raw), {"store": "Target", "default_days": 90})

    def test_extract_json_object_raises_when_missing(self):
        with self.assertRaises(ValueError):
            extract_json_object("no json here")

    def test_clean_store_name_strips_unsafe_characters(self):
        self.assertEqual(clean_store_name("  Best   Buy!! <script> "), "Best Buy script")

    def test_sanitize_ics_text_removes_delimiters(self):
        self.assertEqual(sanitize_ics_text("Store,\nName;\\Test"), "Store  Name  Test")

    def test_describe_external_error_uses_logging(self):
        with self.assertLogs("app.core.errors", level="WARNING") as captured:
            reason = describe_external_error(RuntimeError("upstream timeout"))
        self.assertEqual(reason, "upstream timeout")
        self.assertTrue(any("upstream timeout" in entry for entry in captured.output))

    def test_describe_external_error_hides_provider_names(self):
        raw = RuntimeError("429 RESOURCE_EXHAUSTED: Quota exceeded for models/gemini-2.5-flash on generativelanguage.googleapis.com")
        with self.assertLogs("app.core.errors", level="WARNING") as captured:
            reason = describe_external_error(raw)
        self.assertNotIn("gemini", reason.lower())
        self.assertNotIn("google", reason.lower())
        self.assertTrue(any("gemini" in entry.lower() for entry in captured.output))

    def test_compute_deadlines_applies_product_exception(self):
        purchase = date(2026, 10, 1)
        policy = {
            "default_days": 30,
            "exceptions": [{"match": ["electronics"], "days": 15, "note": "shorter window"}],
        }
        items = [
            {"name": "HDMI Cable", "category": "electronics"},
            {"name": "T-Shirt", "category": "clothing"},
        ]
        result = deadline_service.compute_deadlines(purchase, policy, items)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["deadline"], "2026-10-16")
        self.assertEqual(result["items"][0]["days"], 15)
        self.assertEqual(result["items"][1]["days"], 30)

    def test_compute_deadlines_handles_no_time_limit(self):
        policy = {"default_days": None, "no_time_limit": True, "exceptions": []}
        result = deadline_service.compute_deadlines(date(2026, 10, 1), policy, [])
        self.assertEqual(result["status"], "no_limit")
        self.assertIsNone(result["deadline"])

    def test_render_ics_document_contains_alarms(self):
        ics = calendar_service.render_ics_document(42, "Target", date(2026, 12, 25))
        self.assertIn("UID:doreturn-42@local", ics)
        self.assertIn("DTSTART;VALUE=DATE:20261225", ics)
        self.assertIn("TRIGGER:-P7D", ics)
        self.assertIn("TRIGGER:-P3D", ics)
        self.assertIn("TRIGGER:-P1D", ics)

    def test_seo_robots_sitemap_and_og_image(self):
        robots = seo_service.build_robots_txt("https://doreturn.example")
        self.assertIn("Sitemap: https://doreturn.example/sitemap.xml", robots)
        sitemap = seo_service.build_sitemap_xml("https://doreturn.example")
        self.assertIn("<loc>https://doreturn.example/privacy</loc>", sitemap)
        head = seo_service.build_seo_head("/", "https://doreturn.example")
        self.assertIn('property="og:image" content="https://doreturn.example/og-image.png"', head)

    def test_create_app_fails_fast_without_gemini_api_key(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_settings = make_test_settings(tmpdir, gemini_api_key="")
            with config.override_settings(bad_settings):
                with self.assertRaises(RuntimeError) as ctx:
                    create_app(initialize_db=False)
            self.assertIn("GEMINI_API_KEY", str(ctx.exception))


class ApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        rate_limiter.reset()
        reset_gemini_client()
        self._tmpdir = tempfile.TemporaryDirectory()
        self._test_settings = make_test_settings(self._tmpdir.name)
        config.set_settings(self._test_settings)
        init_db()
        self.client = TestClient(create_app(initialize_db=False))

    def tearDown(self):
        config.set_settings(None)
        reset_gemini_client()
        self._tmpdir.cleanup()

    def test_health_and_security_headers(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"ok": True})
        self.assertEqual(res.headers.get("x-robots-tag"), "noindex")
        self.assertEqual(res.headers.get("x-frame-options"), "DENY")

    def test_missing_client_id_rejected(self):
        res = self.client.get("/api/receipts")
        self.assertEqual(res.status_code, 401)

    @patch("app.services.receipt_service.lookup_policy")
    def test_receipt_full_lifecycle_and_isolation(self, mock_lookup):
        mock_lookup.return_value = {
            "default_days": 30,
            "counted_from": "purchase",
            "exceptions": [],
            "confidence": "high",
            "verified_at": "2026-12-10",
        }
        headers = {"X-Client-Id": VALID_CLIENT_ID}
        purchase_day = (date.today() - timedelta(days=5)).isoformat()

        created = self.client.post(
            "/api/receipts",
            headers=headers,
            json={"store": "Target", "purchase_date": purchase_day, "country": "US", "items": []},
        )
        self.assertEqual(created.status_code, 200)
        receipt = created.json()
        self.assertEqual(receipt["store"], "Target")
        self.assertEqual(receipt["status"], "ok")
        rid = receipt["id"]

        # Other client cannot see this receipt
        other_list = self.client.get("/api/receipts", headers={"X-Client-Id": OTHER_CLIENT_ID})
        self.assertEqual(other_list.json(), [])

        # Manual policy update
        updated = self.client.put(
            f"/api/receipts/{rid}/policy",
            headers=headers,
            json={"default_days": 60, "no_time_limit": False, "conditions": "Receipt required", "exceptions": []},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["policy"]["confidence"], "manual")
        self.assertEqual(updated.json()["policy"]["default_days"], 60)

        # Recheck with low confidence preserves manual policy (409 Conflict)
        mock_lookup.return_value = {"default_days": None, "exceptions": [], "confidence": "low"}
        recheck_res = self.client.post(f"/api/receipts/{rid}/recheck", headers=headers)
        self.assertEqual(recheck_res.status_code, 409)

        # ICS calendar export
        ics_res = self.client.get(f"/api/receipts/{rid}/ics", headers=headers)
        self.assertEqual(ics_res.status_code, 200)
        self.assertIn("text/calendar", ics_res.headers["content-type"])
        self.assertIn("BEGIN:VCALENDAR", ics_res.text)

        # Report creation + admin listing
        rep = self.client.post(
            "/api/reports",
            headers=headers,
            json={"receipt_id": rid, "kind": "wrong_policy", "message": "Should be 90 days"},
        )
        self.assertEqual(rep.status_code, 200)

        self.assertEqual(self.client.get("/api/admin/reports").status_code, 404)
        admin_res = self.client.get("/api/admin/reports", headers={"X-Admin-Token": "secret-admin-token"})
        self.assertEqual(admin_res.status_code, 200)
        self.assertEqual(len(admin_res.json()), 1)
        self.assertEqual(admin_res.json()[0]["snapshot"]["store"], "Target")

        # Export & delete privacy endpoints
        export_res = self.client.get("/api/me/export", headers=headers)
        self.assertEqual(export_res.status_code, 200)
        exported = json.loads(export_res.text)
        self.assertEqual(len(exported["receipts"]), 1)
        self.assertEqual(len(exported["reports"]), 1)

        del_res = self.client.delete("/api/me", headers=headers)
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(self.client.get("/api/receipts", headers=headers).json(), [])

    def test_future_purchase_date_and_no_deadline_ics_errors(self):
        headers = {"X-Client-Id": VALID_CLIENT_ID}
        future_day = (date.today() + timedelta(days=2)).isoformat()
        bad = self.client.post(
            "/api/receipts",
            headers=headers,
            json={"store": "Costco", "purchase_date": future_day, "country": "US", "items": []},
        )
        self.assertEqual(bad.status_code, 422)

        with patch(
            "app.services.receipt_service.lookup_policy",
            return_value={"default_days": None, "no_time_limit": True, "exceptions": [], "confidence": "high"},
        ):
            created = self.client.post(
                "/api/receipts",
                headers=headers,
                json={"store": "Costco", "purchase_date": date.today().isoformat(), "country": "US", "items": []},
            )
        self.assertEqual(created.status_code, 200)
        rid = created.json()["id"]
        self.assertEqual(created.json()["status"], "no_limit")
        ics_res = self.client.get(f"/api/receipts/{rid}/ics", headers=headers)
        self.assertEqual(ics_res.status_code, 409)

    def test_receipt_creation_falls_back_when_policy_lookup_fails(self):
        headers = {"X-Client-Id": VALID_CLIENT_ID}
        with patch("app.services.policy_service.generate_with_google_search", side_effect=RuntimeError("network down")):
            with self.assertLogs("app.core.errors", level="WARNING"):
                created = self.client.post(
                    "/api/receipts",
                    headers=headers,
                    json={"store": "Target", "purchase_date": date.today().isoformat(), "country": "US", "items": []},
                )
        self.assertEqual(created.status_code, 200)
        body = created.json()
        self.assertEqual(body["status"], "unknown")
        self.assertEqual(body["policy"]["confidence"], "unverified")
        self.assertIn("network down", body["policy"]["lookup_error"])

    @patch("app.services.policy_service.generate_with_google_search")
    def test_policy_cache_hit_and_ttl_and_low_confidence_bypass(self, mock_search):
        high_conf_json = json.dumps(
            {
                "default_days": 90,
                "counted_from": "purchase",
                "exceptions": [],
                "source_url": "https://www.target.com/returns",
                "confidence": "high",
            }
        )
        mock_search.return_value = GroundedResponse(text=high_conf_json, grounded=True)

        # First call populates cache; second call hits cache without another AI call.
        first = policy_service.lookup_policy("Target", "US", [])
        second = policy_service.lookup_policy("Target", "US", [])
        self.assertEqual(first["default_days"], 90)
        self.assertEqual(second["default_days"], 90)
        self.assertEqual(mock_search.call_count, 1)

        # Expired cache entry (> POLICY_TTL_DAYS old) forces a fresh lookup.
        cache_key = policy_service.build_policy_cache_key("Target", "US")
        expired_iso = (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=POLICY_TTL_DAYS + 1)).isoformat()
        policy_cache_repo.upsert_cached_policy(cache_key, first, expired_iso)
        policy_service.lookup_policy("Target", "US", [])
        self.assertEqual(mock_search.call_count, 2)

        # Ungrounded Gemini response is downgraded to low confidence and is not served from cache.
        mock_search.return_value = GroundedResponse(text=high_conf_json, grounded=False)
        low_first = policy_service.lookup_policy("Best Buy", "US", [])
        self.assertEqual(low_first["confidence"], "low")
        policy_service.lookup_policy("Best Buy", "US", [])
        self.assertEqual(mock_search.call_count, 4)

    @patch("app.services.policy_service.generate_json_text")
    @patch("app.services.policy_service.find_official_policy_pages")
    def test_tavily_source_verification_rejects_invented_url(self, mock_pages, mock_json_text):
        tavily_settings = make_test_settings(self._tmpdir.name, tavily_api_key="tvly-test")
        mock_pages.return_value = [{"url": "https://www.ikea.com/returns", "text": "365 days return window."}]
        mock_json_text.return_value = json.dumps(
            {
                "default_days": 365,
                "exceptions": [],
                "source_url": "https://some-blog.example/ikea",
                "confidence": "high",
            }
        )
        with config.override_settings(tavily_settings):
            policy = policy_service.lookup_policy("IKEA", "US", [])
        self.assertIsNone(policy["source_url"])
        self.assertEqual(policy["confidence"], "low")
        self.assertEqual(policy["checked_urls"], ["https://www.ikea.com/returns"])

    def test_policy_lookup_api_validation_and_daily_ai_cap(self):
        headers = {"X-Client-Id": VALID_CLIENT_ID}
        invalid_res = self.client.post(
            "/api/policy/lookup",
            headers=headers,
            json={"store": "!!!", "country": "US"},
        )
        self.assertEqual(invalid_res.status_code, 422)

        capped_settings = make_test_settings(self._tmpdir.name, daily_ai_cap=1)
        high_conf_json = json.dumps({"default_days": 30, "exceptions": [], "confidence": "high"})
        with config.override_settings(capped_settings):
            with patch(
                "app.services.policy_service.generate_with_google_search",
                return_value=GroundedResponse(text=high_conf_json, grounded=True),
            ):
                first = self.client.post(
                    "/api/policy/lookup",
                    headers=headers,
                    json={"store": "Walmart", "country": "US"},
                )
                second = self.client.post(
                    "/api/policy/lookup",
                    headers=headers,
                    json={"store": "Uniqlo", "country": "US"},
                )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 503)

    def test_api_rate_limiting_per_client_and_per_ip(self):
        headers = {"X-Client-Id": VALID_CLIENT_ID}
        payload = {"kind": "bug", "message": "Testing rate limit behavior"}

        # /api/reports allows 10 requests per client per hour
        for _ in range(10):
            res = self.client.post("/api/reports", headers=headers, json=payload)
            self.assertEqual(res.status_code, 200)

        blocked = self.client.post("/api/reports", headers=headers, json=payload)
        self.assertEqual(blocked.status_code, 429)

        # Another client ID from the same IP still succeeds until the per-IP limit (30) is reached
        other_res = self.client.post("/api/reports", headers={"X-Client-Id": OTHER_CLIENT_ID}, json=payload)
        self.assertEqual(other_res.status_code, 200)

        # Exhaust remaining IP quota across fresh client IDs (10 + 1 + 19 = 30)
        for idx in range(19):
            cid = f"{idx:08d}-2222-3333-4444-555555555555"
            res = self.client.post("/api/reports", headers={"X-Client-Id": cid}, json=payload)
            self.assertEqual(res.status_code, 200)

        ip_blocked = self.client.post(
            "/api/reports",
            headers={"X-Client-Id": "99999999-2222-3333-4444-555555555555"},
            json=payload,
        )
        self.assertEqual(ip_blocked.status_code, 429)

    def test_scan_upload_validation_and_success_flow(self):
        headers = {"X-Client-Id": VALID_CLIENT_ID}

        # Unsupported MIME type -> 415
        bad_mime = self.client.post(
            "/api/scan",
            headers=headers,
            files={"file": ("doc.pdf", b"%PDF-1.4", "application/pdf")},
        )
        self.assertEqual(bad_mime.status_code, 415)

        # Empty upload -> 422
        empty = self.client.post(
            "/api/scan",
            headers=headers,
            files={"file": ("empty.png", b"", "image/png")},
        )
        self.assertEqual(empty.status_code, 422)

        # Oversized Content-Length header -> 413
        oversized_header = self.client.post(
            "/api/scan",
            headers={**headers, "Content-Length": str(MAX_CONTENT_LENGTH + 1)},
            files={"file": ("receipt.jpg", b"\xff\xd8\xff", "image/jpeg")},
        )
        self.assertEqual(oversized_header.status_code, 413)

        # Oversized image payload -> 413
        too_big = self.client.post(
            "/api/scan",
            headers=headers,
            files={"file": ("huge.png", b"0" * (MAX_UPLOAD_BYTES + 1), "image/png")},
        )
        self.assertEqual(too_big.status_code, 413)

        # Valid upload -> 200 with parsed JSON
        extracted = {
            "store": "Target",
            "country": "US",
            "purchase_date": "2026-12-01",
            "date_ambiguous": False,
            "total": 24.99,
            "currency": "USD",
            "items": [{"name": "Lamp", "category": "other"}],
        }
        with patch("app.services.scan_service.generate_json_from_image", return_value=json.dumps(extracted)):
            ok = self.client.post(
                "/api/scan",
                headers=headers,
                files={"file": ("receipt.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
            )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["store"], "Target")
        self.assertEqual(ok.json()["total"], 24.99)

        # Upstream Gemini error -> 502
        with patch("app.services.scan_service.generate_json_from_image", side_effect=RuntimeError("503 overloaded")):
            with self.assertLogs("app.core.errors", level="WARNING"):
                failed = self.client.post(
                    "/api/scan",
                    headers=headers,
                    files={"file": ("receipt.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
                )
        self.assertEqual(failed.status_code, 502)
        self.assertIn("Could not read the receipt", failed.json()["detail"])

    def test_store_guides_api_sitemap_and_ssr_seo_pages(self):
        # Store directory API is public (no X-Client-Id required)
        list_res = self.client.get("/api/stores")
        self.assertEqual(list_res.status_code, 200)
        stores = list_res.json()
        self.assertGreaterEqual(len(stores), 32)
        slugs = {item["slug"] for item in stores}
        self.assertIn("costco", slugs)
        self.assertIn("walmart", slugs)
        self.assertIn("canadian-tire", slugs)
        self.assertIn("lowes", slugs)
        self.assertIn("rei", slugs)
        self.assertIn("london-drugs", slugs)

        # Holiday 2026 API is public
        holiday_res = self.client.get("/api/stores/holiday-2026")
        self.assertEqual(holiday_res.status_code, 200)
        self.assertIn("Holiday Return Deadlines", holiday_res.json()["title"])
        self.assertGreaterEqual(len(holiday_res.json()["stores"]), 8)

        # Single store detail API + 404 on unknown slug
        costco_res = self.client.get("/api/stores/costco")
        self.assertEqual(costco_res.status_code, 200)
        self.assertEqual(costco_res.json()["name"], "Costco")
        self.assertTrue(len(costco_res.json()["faqs"]) >= 2)
        self.assertEqual(self.client.get("/api/stores/nonexistent-store").status_code, 404)

        # Sitemap includes /stores, /holiday-returns-2026, and all 32 store guide pages
        sitemap_res = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap_res.status_code, 200)
        self.assertIn("<loc>https://doreturn.example/stores</loc>", sitemap_res.text)
        self.assertIn("<loc>https://doreturn.example/holiday-returns-2026</loc>", sitemap_res.text)
        self.assertIn("<loc>https://doreturn.example/stores/costco</loc>", sitemap_res.text)
        self.assertIn("<loc>https://doreturn.example/stores/best-buy</loc>", sitemap_res.text)
        self.assertIn("<loc>https://doreturn.example/stores/london-drugs</loc>", sitemap_res.text)

        # SSR SEO HTML injection for /, /stores, /holiday-returns-2026, and /stores/costco
        dist_dir = Path(self._tmpdir.name) / "fake_dist"
        dist_dir.mkdir(parents=True, exist_ok=True)
        (dist_dir / "index.html").write_text(
            '<!doctype html><html><head><title>Old</title><meta name="description" content="old" /></head>'
            '<body><div id="root"></div></body></html>',
            encoding="utf-8",
        )
        with config.override_settings(make_test_settings(self._tmpdir.name, static_dir=dist_dir)):
            home_res = self.client.get("/")
            self.assertEqual(home_res.status_code, 200)
            self.assertIn('"@type": "FAQPage"', home_res.text)
            self.assertIn('href="/stores/costco"', home_res.text)
            self.assertIn('href="/holiday-returns-2026"', home_res.text)

            dir_res = self.client.get("/stores")
            self.assertEqual(dir_res.status_code, 200)
            self.assertIn('"@type": "BreadcrumbList"', dir_res.text)
            self.assertIn("Costco Return Policy", dir_res.text)

            holiday_html_res = self.client.get("/holiday-returns-2026")
            self.assertEqual(holiday_html_res.status_code, 200)
            self.assertIn("Holiday Return Deadlines 2026", holiday_html_res.text)
            self.assertIn('"@type": "FAQPage"', holiday_html_res.text)

            store_res = self.client.get("/stores/costco")
            self.assertEqual(store_res.status_code, 200)
            self.assertIn("Costco Return Policy &amp; Deadline Calculator", store_res.text)
            self.assertIn('href="https://doreturn.example/stores/costco"', store_res.text)
            self.assertIn('"@type": "FAQPage"', store_res.text)

            self.assertEqual(self.client.get("/stores/unknown-shop").status_code, 404)

            # Verify HEAD returns 200 on every SEO route, robots.txt, sitemap.xml, and llms.txt
            for head_path in ("/", "/stores", "/holiday-returns-2026", "/stores/costco", "/robots.txt", "/sitemap.xml", "/llms.txt"):
                hres = self.client.head(head_path)
                self.assertEqual(hres.status_code, 200, f"HEAD {head_path} failed: {hres.status_code}")

            # Verify Referrer-Policy, sitemap <lastmod>/<priority>, and llms.txt content
            self.assertEqual(home_res.headers.get("referrer-policy"), "strict-origin-when-cross-origin")
            self.assertIn("<lastmod>", sitemap_res.text)
            self.assertIn("<priority>1.0</priority>", sitemap_res.text)
            self.assertIn('"@type": "HowTo"', home_res.text)
            self.assertIn('"@type": "ItemList"', dir_res.text)
            llms_res = self.client.get("/llms.txt")
            self.assertEqual(llms_res.status_code, 200)
            self.assertIn("Costco Return Policy", llms_res.text)

            # Server-side analytics: records human view, external referrer host, and bot crawl separately
            self.client.get(
                "/stores/walmart",
                headers={"User-Agent": "Mozilla/5.0 Chrome/120.0", "Referer": "https://www.reddit.com/r/Frugal/"},
            )
            self.client.get(
                "/stores/amazon",
                headers={"User-Agent": "Googlebot/2.1 (+http://www.google.com/bot.html)"},
            )
            self.assertEqual(self.client.get("/api/admin/stats").status_code, 404)
            stats_res = self.client.get("/api/admin/stats?days=7", headers={"X-Admin-Token": "secret-admin-token"})
            self.assertEqual(stats_res.status_code, 200)
            stats = stats_res.json()
            self.assertGreaterEqual(stats["total_human_views"], 1)
            self.assertGreaterEqual(stats["total_bot_crawls"], 1)
            self.assertTrue(any(r["host"] == "reddit.com" for r in stats["top_referrers"]))
            self.assertTrue(any(p["path"] == "/stores/amazon" for p in stats["top_bot_pages"]))


if __name__ == "__main__":
    unittest.main()
