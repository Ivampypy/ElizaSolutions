"""Real-artifact inference checks; no model training and no generated predictions."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from contracts import ServiceError
from local_model import LocalCatBoostPredictor

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class LocalModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.predictor = LocalCatBoostPredictor(PROJECT_ROOT)
        cls.inference = pd.read_csv(PROJECT_ROOT / "prepared_data/inference_data.csv", nrows=774)
        keys = ["user_id", "month_index", "category_id", "rate_pct", "feature_cutoff_month",
                "official_organic_mean_category_spend_rub", "policy_start_month", "policy_end_month",
                "policy_duration_months", "candidate_policy_month_1_rate_pct",
                "candidate_policy_month_2_rate_pct", "candidate_policy_month_3_rate_pct"]
        columns = list(dict.fromkeys(keys + cls.predictor.feature_columns))
        cls.rows = cls.inference[columns].astype(object).where(pd.notna(cls.inference[columns]), None).to_dict("records")

    def test_loaded_models_match_metadata_and_record_provenance(self):
        model = self.predictor
        self.assertEqual(model.classifier.feature_names_, model.feature_columns)
        self.assertEqual(model.regressor.feature_names_, model.feature_columns)
        self.assertEqual(model.categorical_columns, ["gender", "slug"])
        self.assertEqual(len(model.feature_columns), 33)
        self.assertEqual(model.classifier.tree_count_, 1099)
        self.assertEqual(model.regressor.tree_count_, 697)
        self.assertEqual(model.training_membership["training_rows"], 168850)
        self.assertEqual(len(model.trained_ids), 1535)
        self.assertEqual(model.inference_calendar, ["2025-10", "2025-11", "2025-12"])
        self.assertEqual(model.feature_cutoff_month, 21)
        self.assertTrue(model.model_version.startswith("catboost-hurdle-"))
        json.dumps(model.artifact_provenance, allow_nan=False)
        self.assertAlmostEqual({m["name"]: m["value"] for m in model.metrics}["test_mae_rub"], 914.14, places=6)
        self.assertAlmostEqual({m["name"]: m["value"] for m in model.metrics}["test_rmse_rub"], 2340.32, places=6)

    def test_colleague_temporal_split_is_disjoint_by_observation_period(self):
        model = self.predictor
        self.assertEqual(model.unseen_ids, set())
        source = pd.read_csv(PROJECT_ROOT / "prepared_data/training_data.csv", usecols=["user_id","month_index","category_id","data_split"])
        expected = {"train": (168850, {13,14,15,16,17}), "validation": (67540, {18,19}), "test": (67540, {20,21})}
        keys = {}
        for name, (count, months) in expected.items():
            part = source.loc[source.data_split.eq(name)]
            self.assertEqual(len(part), count)
            self.assertEqual(set(part.month_index), months)
            keys[name] = set(part[["user_id","month_index","category_id"]].itertuples(index=False, name=None))
        self.assertFalse(keys["train"] & keys["test"])
        self.assertFalse(keys["validation"] & keys["test"])
        self.assertEqual(model.split_ids["test"], model.trained_ids)
        test = next(s for s in model.split_summary if s["name"] == "test")
        self.assertFalse(test["used_for_fitting"])
        self.assertFalse(test["used_for_model_selection"])

    def test_prediction_matches_saved_quarter_policy_artifact(self):
        output = self.predictor.predict(self.rows)
        self.assertEqual(len(output), len(self.rows))
        self.assertTrue(all(np.isfinite(row["expected_spend_rub"]) and row["expected_spend_rub"] >= 0 for row in output))
        predicted = pd.DataFrame(output).groupby(["user_id", "category_id", "rate_pct"], as_index=False)["expected_spend_rub"].sum()
        saved = pd.read_csv(PROJECT_ROOT / "models_artifacts/policy_3m_uplift_forecast.csv")
        joined = predicted[predicted.rate_pct > 0].merge(saved, on=["user_id", "category_id", "rate_pct"], validate="one_to_one")
        self.assertEqual(len(joined), 214)
        np.testing.assert_allclose(joined.expected_spend_rub, joined.pred_3m_spend_rub, rtol=1e-10, atol=1e-8)
        zero = predicted[predicted.rate_pct == 0].rename(columns={"expected_spend_rub":"actual_zero"})
        baseline = joined.merge(zero[["user_id", "category_id", "actual_zero"]], on=["user_id", "category_id"], validate="many_to_one")
        np.testing.assert_allclose(baseline.actual_zero, baseline.pred_3m_baseline_spend_rub, rtol=1e-10, atol=1e-8)

    def test_missing_numeric_values_use_native_model_handling(self):
        rows = copy.deepcopy(self.rows[:1])
        rows[0]["history_category_recency_days"] = None
        output = self.predictor.predict(rows)
        self.assertEqual(len(output), 1)
        self.assertGreaterEqual(output[0]["expected_spend_rub"], 0)

    def test_invalid_missing_or_duplicate_features_fail_without_fallback(self):
        broken = []
        row = copy.deepcopy(self.rows[0]); row.pop("organic_mean_total_spend_rub"); broken.append([row])
        row = copy.deepcopy(self.rows[0]); row["history_category_mean_3m_rub"] = "nan"; broken.append([row])
        row = copy.deepcopy(self.rows[0]); row["history_category_mean_3m_rub"] = float("inf"); broken.append([row])
        row = copy.deepcopy(self.rows[0]); row["gender"] = None; broken.append([row])
        broken.append([copy.deepcopy(self.rows[0]), copy.deepcopy(self.rows[0])])
        broken.append([])
        for rows in broken:
            with self.subTest(rows=rows), self.assertRaises(ServiceError) as error:
                self.predictor.predict(rows)
            self.assertEqual(error.exception.status, 503)

    def test_nonfinite_model_output_is_rejected(self):
        with patch.object(self.predictor.regressor, "predict", return_value=np.array([float("nan")])):
            with self.assertRaises(ServiceError) as error:
                self.predictor.predict(self.rows[:1])
        self.assertEqual(error.exception.status, 503)

    def test_missing_real_artifacts_fail_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ServiceError) as error:
                LocalCatBoostPredictor(temporary)
        self.assertEqual(error.exception.status, 503)


if __name__ == "__main__":
    unittest.main()
