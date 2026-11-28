"""Integration checks against the real release, never synthetic model fixtures."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest

import pandas as pd

try:
    from .real_data import DataIntegrityError, RealDataRepository
except ImportError:
    from real_data import DataIntegrityError, RealDataRepository


def release_root() -> Path:
    override = os.environ.get("ELIZA_PROJECT_ROOT")
    if override:
        return Path(override)
    for parent in Path(__file__).resolve().parents:
        if (parent / "models_artifacts").is_dir() and (parent / "prepared_data").is_dir():
            return parent
    raise RuntimeError("Run tests from the repository, or set ELIZA_PROJECT_ROOT to the real release")


class RealDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = release_root()
        snapshot = os.environ.get("ELIZA_SNAPSHOT_PATH")
        cls.repository = RealDataRepository(cls.root, snapshot_path=snapshot)

    def test_source_population_and_fitted_cluster_coverage(self):
        repo = self.repository
        source = pd.read_csv(self.root / "prepared_data" / "customer_features.csv")
        self.assertEqual({customer["user_id"] for customer in repo.customers}, set(source.user_id))
        self.assertEqual(len(repo.customers), 1535)
        self.assertEqual(repo.segments.groupby("segment_id").size().to_dict(), {0: 17, 1: 347, 2: 375, 3: 402, 4: 367, 5: 27})
        self.assertTrue(all(segment["is_trained_cluster"] for segment in repo.observed["segments"]))
        self.assertEqual(sum(segment["customers"] for segment in repo.observed["segments"]), 1535)
        # Official baseline includes positive error rows; it is not the feature mean.
        self.assertAlmostEqual(repo.observed["budget"]["cap_rub"], 383128.15, places=2)
        self.assertAlmostEqual(sum(segment["organic_monthly_spend_rub"] for segment in repo.observed["segments"]), repo.observed["budget"]["organic_monthly_eligible_spend_rub"], delta=0.03)

    def test_canonical_feature_rows_preserve_full_forecast_universe(self):
        repo = self.repository
        frame = repo.inference_frame
        self.assertIs(frame, repo.inference_frame)
        self.assertEqual(frame.shape, (594045, 58))
        for uid in [0, 199, 1534]:
            rows = repo.inference_rows(uid)
            self.assertEqual(len(rows), 387)
            self.assertEqual({row["month_index"] for row in rows}, {22, 23, 24})
            self.assertEqual({row["feature_cutoff_month"] for row in rows}, {21})
            self.assertEqual(sum(row["rate_pct"] == 0 for row in rows), 66)
            self.assertTrue(all(set(repo.feature_columns).issubset(row) for row in rows))
            json.dumps(rows, allow_nan=False)
        with self.assertRaises(KeyError):
            repo.inference_rows(900001)

    def test_customer_history_is_observed_panel_with_zeros_preserved(self):
        repo = self.repository
        history = repo.customer_history(0)
        source = pd.read_parquet(self.root / "data" / "processed" / "customer_month_category.parquet", filters=[("user_id", "=", 0)], columns=["gross_spend_rub"])
        self.assertEqual(len(history), 21 * 24)
        self.assertEqual({row["source"] for row in history}, {"observed"})
        self.assertEqual(min(row["month"] for row in history), "2024-01")
        self.assertEqual(max(row["month"] for row in history), "2025-09")
        self.assertAlmostEqual(sum(row["spend_rub"] for row in history), source.gross_spend_rub.sum(), places=5)
        self.assertTrue(all(row["spend_rub"] == 0 for row in repo.customer_history(199)))

    def test_artifact_economics_match_supplied_optimized_policy(self):
        repo = self.repository
        selected = repo.submission.merge(repo.policy_forecast, on=["user_id", "category_id", "rate_pct"], validate="one_to_one")
        self.assertEqual(len(selected), 4605)
        self.assertEqual(len(repo.policy_forecast), 164245)
        self.assertEqual(len(repo.segment_offers), 18)
        self.assertAlmostEqual(selected.nominal_cashback_cost_horizon_rub.sum(), 97478.710325, places=5)
        self.assertAlmostEqual(selected.incremental_3m_spend_rub.sum(), 5826834.376492865, places=5)
        self.assertAlmostEqual(selected.expected_3m_payout_rub.sum(), 189974.39356580647, places=5)
        self.assertAlmostEqual(selected.expected_net_profit_rub.sum(), 62128.545564456435, places=5)

    def test_stale_cluster_snapshot_fails_without_fallback(self):
        snapshot = json.loads(self.repository.snapshot_path.read_text())
        snapshot["provenance"]["source_sha256"]["models_artifacts/customer_segments.csv"] = "0" * 64
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "stale.json"
            path.write_text(json.dumps(snapshot))
            with self.assertRaisesRegex(DataIntegrityError, "fingerprint"):
                RealDataRepository(self.root, snapshot_path=path)


if __name__ == "__main__":
    unittest.main()
