from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from generate_data import generate_data
from pipeline import load_and_validate, run_pipeline, score_customers


class CustomerRevenueTests(unittest.TestCase):
    def test_generator_creates_relational_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            customers, products, orders = generate_data(Path(directory))
            self.assertEqual(len(customers), 450)
            self.assertEqual(len(products), 40)
            self.assertEqual(len(orders), 2600)
            self.assertTrue(set(orders["customer_id"]).issubset(set(customers["customer_id"])))
            self.assertTrue(set(orders["product_id"]).issubset(set(products["product_id"])))

    def test_rfm_scoring_assigns_every_customer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generate_data(root / "data")
            summary = run_pipeline(root / "data", root / "reports", root / "analytics.db")
            self.assertGreater(summary["total_net_revenue"], 0)
            self.assertGreater(summary["repeat_customer_rate_pct"], 0)
            self.assertTrue((root / "reports" / "customer_segments.csv").exists())

    def test_validation_rejects_negative_revenue(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, _, orders = generate_data(root)
            orders.loc[0, "net_revenue"] = -1
            orders.to_csv(root / "orders.csv", index=False)
            with self.assertRaises(ValueError):
                load_and_validate(root)


if __name__ == "__main__":
    unittest.main()
