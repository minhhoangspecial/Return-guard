"""Unit and API tests for the modular ReturnGuard backend."""
from datetime import date, timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core import config
from app.core.rate_limit import rate_limiter
from app.db.database import init_db
from app.factory import create_app
from app.services import calendar_service, deadline_service, seo_service
from app.utils.json_utils import extract_json_object
from app.utils.text import clean_store_name, sanitize_ics_text

VALID_CLIENT_ID = "11111111-2222-3333-4444-555555555555"
OTHER_CLIENT_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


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
        self.assertIn("UID:returnguard-42@local", ics)
        self.assertIn("DTSTART;VALUE=DATE:20261225", ics)
        self.assertIn("TRIGGER:-P7D", ics)
        self.assertIn("TRIGGER:-P3D", ics)
        self.assertIn("TRIGGER:-P1D", ics)

    def test_seo_robots_and_sitemap(self):
        robots = seo_service.build_robots_txt("https://returnguard.example")
        self.assertIn("Sitemap: https://returnguard.example/sitemap.xml", robots)
        sitemap = seo_service.build_sitemap_xml("https://returnguard.example")
        self.assertIn("<loc>https://returnguard.example/privacy</loc>", sitemap)


class ApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        rate_limiter.reset()
        self._tmpdir = tempfile.TemporaryDirectory()
        db_file = str(Path(self._tmpdir.name) / "test.db")
        self._orig_settings = config.settings
        config.settings = config.Settings(
            gemini_api_key="test-key",
            gemini_model="gemini-3.5-flash-lite",
            gemini_fallback_models=(),
            tavily_api_key=None,
            db_path=db_file,
            admin_token="secret-admin-token",
            allowed_origins=("http://localhost:5173",),
            daily_ai_cap=100,
            trust_proxy=False,
            site_url="https://returnguard.example",
            static_dir=Path(self._tmpdir.name) / "nonexistent_dist",
        )
        # Patch module references to settings so all modules read test settings
        self._patches = [
            patch("app.core.security.settings", config.settings),
            patch("app.core.rate_limit.settings", config.settings),
            patch("app.db.database.settings", config.settings),
            patch("app.services.usage_service.settings", config.settings),
            patch("app.services.policy_service.settings", config.settings),
            patch("app.services.seo_service.settings", config.settings),
            patch("app.factory.settings", config.settings),
        ]
        for p in self._patches:
            p.start()
        init_db(db_file)
        self.client = TestClient(create_app(initialize_db=False))

    def tearDown(self):
        for p in self._patches:
            p.stop()
        config.settings = self._orig_settings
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


if __name__ == "__main__":
    unittest.main()
