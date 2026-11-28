"""Real-artifact portfolio, customer scoring and HTTP integration checks."""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from api import build_server
from client import DashboardClient
from contracts import ServiceError, validate_predictions
from service import DashboardService


@lru_cache(maxsize=1)
def real_service():
    return DashboardService()


class RealPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = real_service()

    def test_default_portfolio_reproduces_saved_optimizer_result(self):
        result = self.service.dashboard()
        self.assertEqual(result["meta"]["mode"], "live")
        self.assertEqual(result["model"]["status"], "connected")
        self.assertEqual(len(result["segments"]), 6)
        self.assertTrue(all(segment["is_trained_cluster"] for segment in result["segments"]))
        summary = result["summary"]
        for name, expected in {
            "nominal_cost_rub": 97478.71, "incremental_spend_rub": 5826834.38,
            "predicted_payout_rub": 189974.39, "profit_proxy_rub": 62128.55,
        }.items():
            self.assertAlmostEqual(summary[name], expected, places=2)
        self.assertEqual(summary["customer_count"], 1535)
        self.assertEqual(summary["offer_count"], 4605)
        self.assertEqual(summary["segment_count"], 6)
        metrics = {metric["name"]:metric["value"] for metric in result["model"]["metrics"]}
        self.assertAlmostEqual(metrics["test_mae_rub"], 914.14, places=6)
        self.assertAlmostEqual(metrics["test_rmse_rub"], 2340.32, places=6)

    def test_reduced_budget_keeps_feasible_constant_segment_policies(self):
        for budget in [0, 25, 50, 100]:
            with self.subTest(budget=budget):
                result = self.service.dashboard(budget_pct=budget)
                offers, summary = result["offers"], result["summary"]
                self.assertLessEqual(summary["nominal_cost_rub"], summary["budget_limit_rub"] + .01)
                self.assertAlmostEqual(sum(r["nominal_cost_rub"] for r in offers), summary["nominal_cost_rub"], places=2)
                policies = defaultdict(list)
                for offer in offers:
                    cat = self.service.catalog[offer["category_id"]]
                    self.assertEqual(offer["source"], "live")
                    self.assertTrue(cat["eligible"])
                    self.assertIn(offer["rate_pct"], cat["allowed_rates_pct"])
                    self.assertLessEqual(offer["rate_pct"], cat["max_rate_pct"])
                    self.assertAlmostEqual(offer["nominal_cost_rub"], offer["organic_baseline_spend_rub"] * offer["rate_pct"] / 100)
                    self.assertAlmostEqual(offer["predicted_payout_rub"], offer["predicted_spend_rub"] * offer["rate_pct"] / 100)
                    policies[(offer["segment_id"], offer["category_id"])].append(offer)
                by_group = defaultdict(set)
                for (group, category), rows in policies.items():
                    by_group[group].add(category)
                    self.assertEqual({r["month"] for r in rows}, {"2025-10", "2025-11", "2025-12"})
                    self.assertEqual(len({r["rate_pct"] for r in rows}), 1)
                self.assertTrue(all(len(categories) <= 3 for categories in by_group.values()))
                if budget == 0:
                    self.assertEqual(summary["nominal_cost_rub"], 0)
                    # Official rules permit cold-start offers with a zero organic
                    # baseline to have zero nominal cost but a positive payout.
                    self.assertTrue(all(row["nominal_cost_rub"] == 0 for row in offers))

    def test_real_customer_scoring_reports_training_membership_and_exact_candidates(self):
        roster = self.service.customers()
        self.assertEqual(len(roster), 1535)
        self.assertTrue(all(row["source"] == "observed" for row in roster))
        self.assertEqual(self.service.customers(unseen_only=True), [])
        test_customers = self.service.customers(split="test")
        self.assertEqual(len(test_customers), 1535)
        self.assertEqual(self.service.predictor.split_summary[2]["rows"], 67540)
        result = self.service.predict(0)
        self.assertEqual(result, self.service.predict(0))
        self.assertEqual(result["source"], "live")
        self.assertEqual(result["customer"]["user_id"], 0)
        self.assertEqual(result["membership"]["status"], "trained")
        self.assertTrue(result["training_membership_verified"])
        self.assertEqual(len(result["curves"]), 129)
        self.assertEqual(len(result["monthly"]), 3)
        self.assertLessEqual(len(result["offers"]), 3)
        self.assertEqual(len({r["category_id"] for r in result["offers"]}), len(result["offers"]))
        self.assertLessEqual(result["summary"]["nominal_cost_rub"], result["summary"]["budget_limit_rub"] + .01)
        with self.assertRaises(ServiceError) as error:
            self.service.predict(1, require_unseen=True)
        self.assertEqual(error.exception.status, 409)
        detail = self.service.customer(0)
        self.assertTrue(detail["history"])
        self.assertTrue(all(row["source"] == "observed" for row in detail["history"]))

    def test_all_allowed_rates_reach_the_api_without_a_fixed_two_percent_override(self):
        result = self.service.predict(0)
        digital = [r for r in result["rate_options"] if r["category_id"] == 14]
        self.assertEqual({r["rate_pct"] for r in digital}, {0, 1, 2, 3, 5, 7, 10})
        self.assertEqual({r["rate_pct"] for r in result["offers"]}, {1, 2})
        self.assertEqual(sum(r["selected"] for r in result["rate_options"]), len(result["offers"]))
        self.assertGreater(len({r["predicted_monthly_rub"] for r in digital}), 3)

    def test_zero_baseline_customer_remains_in_real_data(self):
        detail = self.service.customer(199)
        self.assertEqual(detail["customer"]["organic_cold_start"], 1)
        result = self.service.predict(199)
        self.assertEqual(result["source"], "live")
        self.assertEqual(result["summary"]["budget_limit_rub"], 0)
        self.assertTrue(all(row["nominal_cost_rub"] == 0 for row in result["offers"]))
        self.assertTrue(all(row["predicted_payout_rub"] >= 0 for row in result["offers"]))

    def test_invalid_scenarios_and_unknown_customers_are_rejected(self):
        for options in [{"budget_pct": -1}, {"budget_pct": 101}, {"response_multiplier": float("nan")},
                        {"response_multiplier": 0}, {"response_multiplier": 2},
                        {"max_categories": 2.5}, {"max_categories": True}, {"require_unseen": "true"}]:
            with self.subTest(options=options), self.assertRaises(ServiceError):
                self.service.predict(0, **options)
        with self.assertRaises(ServiceError) as error:
            self.service.predict(999999)
        self.assertEqual(error.exception.status, 404)

    def test_prediction_contract_rejects_partial_duplicate_nan_and_wrong_keys(self):
        rows = [{"user_id":0,"month_index":22,"category_id":1,"rate_pct":0}]
        prediction = {**rows[0], "expected_spend_rub":10}
        for payload in [
            {"model_version":"wrong","predictions":[prediction]},
            {"model_version":"v1","predictions":[]},
            {"model_version":"v1","predictions":[prediction,prediction]},
            {"model_version":"v1","predictions":[prediction | {"expected_spend_rub":float("nan")}]},
            {"model_version":"v1","predictions":[prediction | {"expected_spend_rub":-1}]},
            {"model_version":"v1","predictions":[prediction | {"rate_pct":5}]},
        ]:
            with self.subTest(payload=payload), self.assertRaises(ServiceError):
                validate_predictions(payload, rows, "v1")


class HTTPAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = real_service()
        cls.server = build_server(port=0, service=cls.service)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"
        cls.client = DashboardClient(base_url=cls.origin)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_http_client_matches_embedded_real_service(self):
        self.assertEqual(self.client.dashboard(50), self.service.dashboard(50))
        self.assertEqual(self.client.customers(), self.service.customers())
        self.assertEqual(self.client.customers(unseen_only=True), [])
        self.assertEqual(len(self.client.customers(split="test")), 1535)
        self.assertEqual(self.client.predict(0), self.service.predict(0))
        self.assertEqual(self.client.customer(0), self.service.customer(0))
        self.assertEqual(self.client.model(), self.service.model())

    def test_errors_use_json_and_correct_status(self):
        endpoint = self.origin + "/api/v1"
        requests = [
            (Request(endpoint + "/dashboard?budget_pct=101"), 422),
            (Request(endpoint + "/dashboard?response_multiplier=2"), 422),
            (Request(endpoint + "/dashboard?unknown=1"), 400),
            (Request(endpoint + "/customers/999999"), 404),
            (Request(endpoint + "/customers/1/predict", data=b'{"require_unseen":true}', headers={"Content-Type":"application/json"}), 409),
            (Request(endpoint + "/customers/0/predict", data=b'[]', headers={"Content-Type":"application/json"}), 400),
            (Request(endpoint + "/customers/0/predict", data=b'{"budget_pct":NaN}', headers={"Content-Type":"application/json"}), 400),
            (Request(endpoint + "/customers/0/predict", data=b'{}'), 415),
            (Request(endpoint + "/customers/0/predict", data=b'a'*16385, headers={"Content-Type":"application/json"}), 413),
        ]
        for request, status in requests:
            with self.subTest(url=request.full_url):
                with self.assertRaises(HTTPError) as raised:
                    urlopen(request)
                error = raised.exception
                try:
                    self.assertEqual(error.code, status)
                    self.assertEqual(json.loads(error.read())["schema_version"], "1.0")
                finally:
                    error.close()


if __name__ == "__main__":
    unittest.main()
