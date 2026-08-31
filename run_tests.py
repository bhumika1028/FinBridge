import sys
import unittest
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'finapps.settings')
django.setup()

from fastapi.testclient import TestClient
from api.app import fastapi_app
from apps.insights.ml_engine import compute_insights
import pandas as pd
from pathlib import Path


class TestMLEngine(unittest.TestCase):
    def test_compute_insights_from_sample_csv(self):
        base_dir = Path(__file__).resolve().parent
        sample_csv = base_dir / 'samples' / 'gig_worker_statement_sample.csv'
        self.assertTrue(sample_csv.exists(), "Sample CSV dataset must exist.")

        insights = compute_insights(str(sample_csv), monthly_income=38000.0)

        # Check required fields
        self.assertIn('risk_score', insights)
        self.assertIn('volatility_index', insights)
        self.assertIn('runway_months', insights)
        self.assertIn('runway_days', insights)
        self.assertIn('daily_micro_sip', insights)
        self.assertIn('platform_earnings', insights)
        self.assertIn('welfare_schemes', insights)

        # Check value constraints
        self.assertTrue(0.0 <= insights['risk_score'] <= 100.0)
        self.assertTrue(0.0 <= insights['volatility_index'] <= 100.0)
        self.assertTrue(insights['runway_months'] >= 0.0)
        self.assertTrue(insights['daily_micro_sip'] >= 30.0)

        # Check platform recognition
        platforms = insights['platform_earnings']
        self.assertTrue('Zomato' in platforms or 'Swiggy' in platforms)

    def test_compute_insights_from_dataframe(self):
        df = pd.DataFrame({
            'txn_date': ['2024-01-01', '2024-01-05', '2024-01-10', '2024-02-01', '2024-02-15'],
            'description': ['SWIGGY PAYOUT', 'HPCL PETROL', 'HOUSE RENT', 'ZOMATO CR', 'DMART GROCERY'],
            'type': ['credit', 'debit', 'debit', 'credit', 'debit'],
            'amount': [10000, 400, 5000, 12000, 2000]
        })
        insights = compute_insights(df, monthly_income=25000.0)
        self.assertEqual(insights['income_per_month'], 25000.0)
        self.assertEqual(len(insights['months_covered']), 2)
        self.assertEqual(insights['total_spend_period'], 7400.0)


class TestFastAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(fastapi_app)

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("ok"))
        self.assertEqual(data.get("version"), "1.0.0")

    def test_unauthorized(self):
        res = self.client.get("/insights")
        self.assertEqual(res.status_code, 401)

    def test_public_demo_sandbox(self):
        res = self.client.get("/demo/sample-data")
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertIn("persona", payload)
        self.assertIn("sample_analytics", payload)
        self.assertIn("risk_score", payload["sample_analytics"])

    def test_authorized_insights(self):
        res = self.client.get("/insights", headers={"Authorization": "Bearer demo_bearer_token_finbridge_2025"})
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertIn("data", payload)
        self.assertIn("risk_score", payload["data"])
        self.assertIn("volatility_index", payload["data"])


if __name__ == '__main__':
    runner = unittest.TextTestRunner(verbosity=2)
    suite = unittest.TestLoader().loadTestsFromTestCase(TestMLEngine)
    suite.addTests(unittest.TestLoader().loadTestsFromTestCase(TestFastAPI))
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
