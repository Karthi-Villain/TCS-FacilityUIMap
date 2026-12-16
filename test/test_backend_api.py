"""Backend API & static catalog test suite (run with python -m unittest or pytest)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


class TestCommunity360Backend(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_health(self) -> None:
        res = self.client.get("/api/v1/health")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "ok")
        self.assertIn(body["data_source"], ("csv", "impala"))

    def test_validate_facts(self) -> None:
        res = self.client.get("/api/v1/health/validate-facts")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("consolidated_tables", body)
        self.assertGreaterEqual(len(body["consolidated_tables"]), 15)

    def test_static_catalog(self) -> None:
        res = self.client.get("/api/v1/catalog")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["category_count"], 23)
        self.assertEqual(body["sub_type_count"], 24)
        self.assertEqual(len(body["districts"]), 28)

    def test_filters_merges_static_catalog(self) -> None:
        res = self.client.get("/api/v1/filters")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(len(body["categories"]), 23)
        self.assertEqual(len(body["category_hierarchy"]), 23)
        self.assertGreaterEqual(len(body["districts"]), 28)
        self.assertGreater(len(body["town_points"]), 0)

    def test_facilities_no_default_limit_and_filters(self) -> None:
        res = self.client.get("/api/v1/facilities")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["total"], len(body["items"]))
        self.assertGreater(body["total"], 0)
        self.assertGreater(body["mapped_count"], 0)

        # Mapped-only filter
        res_mapped = self.client.get("/api/v1/facilities?mapped_only=true")
        self.assertEqual(res_mapped.status_code, 200)
        for item in res_mapped.json()["items"]:
            self.assertTrue(item["has_coordinates"])
            self.assertIsNotNone(item["latitude"])
            self.assertIsNotNone(item["longitude"])

        # Category filter
        res_cat = self.client.get("/api/v1/facilities?category=WATER_RESOURCE")
        self.assertEqual(res_cat.status_code, 200)
        for item in res_cat.json()["items"]:
            self.assertEqual(item["facility_category"], "WATER_RESOURCE")

    def test_facility_detail_and_404(self) -> None:
        all_items = self.client.get("/api/v1/facilities").json()["items"]
        first_id = all_items[0]["canonical_facility_id"]

        res = self.client.get(f"/api/v1/facilities/{first_id}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["canonical_facility_id"], first_id)

        res_404 = self.client.get("/api/v1/facilities/NON_EXISTENT_FAC_999999")
        self.assertEqual(res_404.status_code, 404)

    def test_extract_refresh_dry_run(self) -> None:
        res = self.client.get("/api/v1/extract/refresh?write_files=false")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "ok")
        self.assertFalse(body["files_updated"])
        self.assertGreater(body["category_count"], 0)
        self.assertGreater(body["total_facility_count"], 0)
        self.assertIn("categories_summary", body)

    def test_geo_endpoints(self) -> None:
        for ep in ("state", "mask", "districts", "mandals"):
            res = self.client.get(f"/api/v1/geo/{ep}")
            self.assertEqual(res.status_code, 200, f"Failed geo endpoint: {ep}")
            body = res.json()
            self.assertEqual(body["type"], "FeatureCollection")
            self.assertGreater(len(body["features"]), 0)

        towns = self.client.get("/api/v1/geo/towns")
        self.assertEqual(towns.status_code, 200)
        self.assertGreater(len(towns.json()["items"]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
