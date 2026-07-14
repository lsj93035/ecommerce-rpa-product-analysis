import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

import app
from import_excel import import_excel


class QueryApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.temp_dir.name) / "test.db"
        excel_path = Path(__file__).parents[1] / "data" / "jd_bluetooth_earphone_sample_v1_3.xlsx"
        import_excel(excel_path, cls.db_path)
        app.DB_PATH = cls.db_path
        cls.client = TestClient(app.app)

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["product_count"], 36)

    def test_filter(self):
        response = self.client.post(
            "/query",
            json={
                "operation": "filter",
                "conditions": {"price_numeric": {"lt": 200}, "comment_count_numeric": {"gte": 10000}},
                "limit": 10,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json()["metrics"]["matched_count"], 0)

    def test_price_band(self):
        response = self.client.post("/query", json={"operation": "price_band"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("100-199元", response.json()["metrics"]["result"])

    def test_single_query_wrapped_in_array(self):
        response = self.client.post(
            "/query",
            json=[
                {
                    "operation": "top_n",
                    "sort_by": "comment_count_numeric",
                    "sort_order": "desc",
                    "limit": 5,
                }
            ],
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["rows"]), 5)

    def test_null_metric_defaults_to_count(self):
        response = self.client.post(
            "/query",
            json={
                "operation": "top_n",
                "conditions": {},
                "sort_by": "comment_count_numeric",
                "sort_order": "desc",
                "limit": 5,
                "field": None,
                "metric": None,
                "group_by": None,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["rows"]), 5)


if __name__ == "__main__":
    unittest.main()
