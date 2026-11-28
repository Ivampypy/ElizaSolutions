"""Read the canonical preparation release and supplied trained-model artifacts.

This repository never creates customers, history, model metrics, or predictions.
It rejects stale snapshots and conflicting feature schemas instead of falling
back to demonstration data. Source files are opened read-only.
"""
from __future__ import annotations

from collections import OrderedDict
from functools import cached_property
import hashlib
import json
import os
from pathlib import Path
import threading

import numpy as np
import pandas as pd


class DataIntegrityError(ValueError):
    """The supplied data release is incomplete or internally inconsistent."""


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_records(frame: pd.DataFrame) -> list[dict]:
    """Convert pandas missing values to JSON null without inventing values."""
    return frame.astype(object).where(pd.notna(frame), None).to_dict("records")


class RealDataRepository:
    def __init__(self, project_root: str | Path, snapshot_path: str | Path | None = None):
        self.project_root = Path(project_root).resolve()
        self.prepared_dir = self.project_root / "prepared_data"
        self.raw_dir = self.project_root / "data" / "raw"
        self.models_dir = self.project_root / "models_artifacts"
        self.bundle_dir = self.models_dir
        self.snapshot_path = Path(snapshot_path) if snapshot_path else self.project_root / "dashboard" / "dashboard" / "data" / "observed.json"
        self.metadata = json.loads((self.prepared_dir / "feature_metadata.json").read_text(encoding="utf-8"))
        self.feature_columns = list(self.metadata["model_feature_columns"])
        self.observed = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
        self.source_fingerprints: dict[str, str] = {}
        self._verify_snapshot()
        self.segments = pd.read_csv(self.models_dir / "customer_segments.csv")
        self.segment_passport = pd.read_csv(self.models_dir / "segment_passport.csv")
        self.policy_forecast = pd.read_csv(self.bundle_dir / "policy_3m_uplift_forecast.csv")
        self.submission = pd.read_csv(self.project_root / "submission.csv", sep=";")
        self.segment_offers = pd.read_csv(self.bundle_dir / "segment_offers_summary.csv")
        self.model_comparison = pd.read_csv(self.bundle_dir / "model_comparison_test.csv")
        self.clustering_metrics = pd.read_csv(self.models_dir / "clustering_metrics.csv")
        self.elasticity_check = pd.read_csv(self.models_dir / "elasticity_check.csv")
        self.feature_importance = pd.read_csv(self.models_dir / "feature_importance.csv")
        self._validate_artifacts()
        self.customers = [dict(customer, name=f"Customer {customer['user_id']}") for customer in self.observed["customers"]]
        self._customer_ids = {customer["user_id"] for customer in self.customers}
        self._inference_rows_cache: OrderedDict[int, list[dict]] = OrderedDict()
        self._history_cache: OrderedDict[int, list[dict]] = OrderedDict()
        self._cache_lock = threading.Lock()
        self.category_names = {category["id"]: category["name"] for category in self.observed["categories"]}
        for path in sorted(self.models_dir.glob("*")):
            if path.is_file() and path.suffix in {".csv", ".cbm"}:
                self.source_fingerprints[path.relative_to(self.project_root).as_posix()] = file_sha256(path)
        self.source_fingerprints["submission.csv"] = file_sha256(self.project_root / "submission.csv")
        self.provenance = {"kind": "observed_and_trained_model_artifacts", "source_sha256": dict(self.source_fingerprints), "history_source": "data/processed/customer_month_category.parquet", "feature_source": "prepared_data/inference_data.csv", "forecast_source": self.bundle_dir.relative_to(self.project_root).as_posix()+"/policy_3m_uplift_forecast.csv"}

    def _fingerprint(self, path: Path, expected: str | None = None) -> str:
        actual = file_sha256(path)
        if expected and actual != expected:
            raise DataIntegrityError(f"{path.name} does not match its preparation/snapshot fingerprint; rebuild the observed snapshot from this release.")
        key = path.relative_to(self.project_root).as_posix()
        self.source_fingerprints[key] = actual
        return actual

    def _verify_snapshot(self) -> None:
        self._fingerprint(self.prepared_dir / "feature_metadata.json", self.observed["model_preparation"]["source_sha256"])
        for name in ["customer_features", "training_data", "inference_data"]:
            entry = self.metadata["datasets"][name]
            self._fingerprint(self.prepared_dir / entry["file"], entry["csv_sha256"])
        panel_digest = self.metadata.get("eda_cache_sha256", {}).get("customer_month_category.parquet")
        if not panel_digest:
            raise DataIntegrityError("Preparation metadata does not identify the source historical panel")
        self._fingerprint(self.project_root / "data" / "processed" / "customer_month_category.parquet", panel_digest)
        if self.observed["customer_contract"]["source_sha256"] != self.metadata["datasets"]["customer_features"]["csv_sha256"]:
            raise DataIntegrityError("Observed customers do not match the canonical preparation release")
        digests = self.observed["provenance"].get("source_sha256", {})
        for name, expected in digests.items():
            path = self.project_root / name if "/" in name else self.raw_dir / name
            self._fingerprint(path, expected)
        for name in ["models_artifacts/customer_segments.csv", "models_artifacts/segment_passport.csv"]:
            if name not in digests:
                raise DataIntegrityError("Observed snapshot predates fitted clusters; rebuild it with build_observed_snapshot.py")
        if self.observed["model_preparation"]["feature_columns"] != self.feature_columns:
            raise DataIntegrityError("Snapshot and canonical model feature allowlists disagree")

    @staticmethod
    def _unique(frame: pd.DataFrame, columns: list[str], name: str) -> None:
        if any(column not in frame for column in columns) or frame.duplicated(columns).any() or frame[columns].isna().any().any():
            raise DataIntegrityError(f"{name}: missing/null/duplicate key {columns}")

    def _validate_artifacts(self) -> None:
        users = {customer["user_id"] for customer in self.observed["customers"]}
        self._unique(self.segments, ["user_id"], "customer_segments.csv")
        self._unique(self.segment_passport, ["segment_id"], "segment_passport.csv")
        if set(self.segments.user_id) != users:
            raise DataIntegrityError("Fitted cluster assignments must cover every observed customer exactly once")
        counts = self.segments.groupby("segment_id").size()
        if set(counts.index) != set(self.segment_passport.segment_id):
            raise DataIntegrityError("Segment passport does not cover fitted cluster IDs")
        if any(counts.loc[int(row.segment_id)] != row.clients_count for row in self.segment_passport.itertuples()):
            raise DataIntegrityError("Segment passport counts disagree with customer assignments")
        assignments = self.segments.set_index("user_id")
        for customer in self.observed["customers"]:
            row = assignments.loc[customer["user_id"]]
            if str(row.segment_id) != customer.get("segment_id") or row.segment_name != customer.get("segment_name"):
                raise DataIntegrityError("Observed customer cluster assignment is stale")
        if not all(segment["is_trained_cluster"] for segment in self.observed["segments"]):
            raise DataIntegrityError("Dashboard segments must be supplied fitted clusters")

        forecasts = self.policy_forecast
        self._unique(forecasts, ["user_id", "category_id", "rate_pct"], "policy_3m_uplift_forecast.csv")
        self._unique(forecasts, ["candidate_policy_id"], "policy_3m_uplift_forecast.csv")
        categories = {category["id"]: category for category in self.observed["categories"] if category["eligible"]}
        allowed_pairs = {(category_id, rate) for category_id, category in categories.items() for rate in category["allowed_rates_pct"]}
        if set(forecasts.user_id) != users or len(forecasts) != len(users) * len(allowed_pairs):
            raise DataIntegrityError("Forecast table does not cover the complete feasible customer/category/rate universe")
        if set(zip(forecasts.category_id, forecasts.rate_pct)) != allowed_pairs:
            raise DataIntegrityError("Forecast table contains ineligible categories or rates")
        numeric = ["official_organic_mean_category_spend_rub", "nominal_cashback_cost_horizon_rub", "pred_3m_spend_rub", "pred_3m_baseline_spend_rub", "incremental_3m_spend_rub", "expected_3m_payout_rub", "expected_net_profit_rub", "m_c"]
        if not np.isfinite(forecasts[numeric].to_numpy(dtype=float)).all():
            raise DataIntegrityError("Forecast table contains missing or non-finite economic values")
        if (forecasts[[column for column in numeric if column != "expected_net_profit_rub"]] < 0).any().any():
            raise DataIntegrityError("Forecast table contains negative spending or costs")
        checks = {
            "nominal cost": (forecasts.nominal_cashback_cost_horizon_rub, forecasts.rate_pct / 100 * 3 * forecasts.official_organic_mean_category_spend_rub),
            "incremental spend": (forecasts.incremental_3m_spend_rub, np.maximum(0, forecasts.pred_3m_spend_rub - forecasts.pred_3m_baseline_spend_rub)),
            "expected payout": (forecasts.expected_3m_payout_rub, forecasts.pred_3m_spend_rub * forecasts.rate_pct / 100),
            "profit proxy": (forecasts.expected_net_profit_rub, forecasts.incremental_3m_spend_rub * forecasts.m_c - forecasts.expected_3m_payout_rub),
        }
        for label, (actual, expected) in checks.items():
            if not np.allclose(actual, expected, atol=1e-6, rtol=1e-9):
                raise DataIntegrityError(f"Forecast {label} does not reconcile with notebook arithmetic")
        for category_id, group in forecasts.groupby("category_id"):
            if not np.allclose(group.m_c, categories[category_id]["margin"]):
                raise DataIntegrityError("Forecast margin differs from the authoritative category catalog")

        self._unique(self.segment_offers, ["segment_id", "category_id"], "segment_offers_summary.csv")
        if (self.segment_offers.groupby("segment_id").size() > 3).any():
            raise DataIntegrityError("Segment policy has more than three categories")
        self._unique(self.submission, ["user_id", "category_id"], "submission.csv")
        expected_submission = self.segments[["user_id", "segment_id"]].merge(self.segment_offers[["segment_id", "category_id", "rate_pct"]], on="segment_id", validate="many_to_many")[["user_id", "category_id", "rate_pct"]]
        expected_keys = set(expected_submission.itertuples(index=False, name=None))
        if expected_keys != set(self.submission.itertuples(index=False, name=None)):
            raise DataIntegrityError("submission.csv disagrees with the supplied segment policy")
        selected = self.submission.merge(forecasts, on=["user_id", "category_id", "rate_pct"], how="left", validate="one_to_one", indicator=True)
        if not selected._merge.eq("both").all():
            raise DataIntegrityError("Submission includes an offer absent from model forecasts")
        if selected.nominal_cashback_cost_horizon_rub.sum() > self.metadata["official_nominal_budget_rub"] * (1 + 1e-9):
            raise DataIntegrityError("Submission exceeds the official nominal budget")
        joined = selected.merge(self.segments[["user_id", "segment_id"]], on="user_id", validate="many_to_one")
        columns = {"incremental_3m_spend_rub": "seg_incremental_spend_rub", "expected_3m_payout_rub": "seg_expected_payout_rub", "expected_net_profit_rub": "seg_net_profit_rub", "nominal_cashback_cost_horizon_rub": "seg_budget_cost_rub"}
        aggregates = joined.groupby(["segment_id", "category_id", "rate_pct"])[list(columns)].sum().rename(columns=columns)
        provided = self.segment_offers.set_index(["segment_id", "category_id", "rate_pct"])
        if set(aggregates.index) != set(provided.index):
            raise DataIntegrityError("Segment policy keys fail to reconcile")
        for column in columns.values():
            if not np.allclose(aggregates[column].sort_index(), provided[column].sort_index(), atol=1e-6, rtol=1e-9):
                raise DataIntegrityError(f"Segment policy {column} fails to reconcile with individual forecasts")

    @cached_property
    def inference_frame(self) -> pd.DataFrame:
        """Load the exact raw-feature CSV once; old encoded Parquet is unused."""
        entry = self.metadata["datasets"]["inference_data"]
        frame = pd.read_csv(self.prepared_dir / entry["file"], dtype={column: "str" for column in self.metadata["categorical_feature_names"]})
        if frame.shape != tuple(entry["shape"]) or list(frame.columns) != entry["columns"]:
            raise DataIntegrityError("Canonical inference CSV differs from its declared schema/shape")
        self._unique(frame, ["user_id", "month_index", "category_id", "rate_pct"], "inference_data.csv")
        if set(frame.user_id) != self._customer_ids or set(frame.month_index) != {22, 23, 24} or not frame.feature_cutoff_month.eq(21).all():
            raise DataIntegrityError("Inference customer universe/months/frozen cutoff disagree with the preparation contract")
        if any(column not in frame for column in self.feature_columns):
            raise DataIntegrityError("Canonical inference data lacks model features")
        for column in ["policy_start_month", "policy_end_month", "policy_duration_months"]:
            expected = {"policy_start_month": 22, "policy_end_month": 24, "policy_duration_months": 3}[column]
            if not frame[column].eq(expected).all():
                raise DataIntegrityError("Inference data has a different forecast policy horizon")
        for column in ["candidate_policy_month_1_rate_pct", "candidate_policy_month_2_rate_pct", "candidate_policy_month_3_rate_pct"]:
            if not frame[column].eq(frame.rate_pct).all():
                raise DataIntegrityError("Inference policy does not hold rates constant across the horizon")
        return frame

    def _cached_rows(self, cache: OrderedDict, uid: int) -> list[dict] | None:
        with self._cache_lock:
            rows = cache.get(uid)
            if rows is not None:
                cache.move_to_end(uid)
            return rows

    def _remember_rows(self, cache: OrderedDict, uid: int, rows: list[dict]) -> list[dict]:
        with self._cache_lock:
            cache[uid] = rows
            cache.move_to_end(uid)
            while len(cache) > 128:
                cache.popitem(last=False)
        return rows

    def inference_rows(self, uid: int) -> list[dict]:
        if isinstance(uid, bool) or uid not in self._customer_ids:
            raise KeyError(f"Unknown source customer {uid}")
        cached = self._cached_rows(self._inference_rows_cache, uid)
        if cached is not None:
            return cached
        rows = json_records(self.inference_frame.loc[self.inference_frame.user_id.eq(uid)].copy())
        return self._remember_rows(self._inference_rows_cache, uid, rows)

    def candidate_rows(self, uid: int) -> list[dict]:
        return self.inference_rows(uid)

    def customer_history(self, uid: int) -> list[dict]:
        if isinstance(uid, bool) or uid not in self._customer_ids:
            raise KeyError(f"Unknown source customer {uid}")
        cached = self._cached_rows(self._history_cache, uid)
        if cached is not None:
            return cached
        path = self.project_root / "data" / "processed" / "customer_month_category.parquet"
        columns = ["user_id", "month_index", "category_id", "gross_spend_rub", "source_observed"]
        frame = pd.read_parquet(path, columns=columns, filters=[("user_id", "=", uid)])
        self._unique(frame, ["user_id", "month_index", "category_id"], "customer history panel")
        if set(frame.month_index) != set(range(1, 22)) or len(frame) != 21 * len(self.category_names) or not frame.source_observed.eq(True).all():
            raise DataIntegrityError("Historical panel is not a complete observed monthly/category history")
        if not np.isfinite(frame.gross_spend_rub).all() or frame.gross_spend_rub.lt(0).any():
            raise DataIntegrityError("Historical positive error-free purchase spend is invalid")
        rows = []
        for row in frame.sort_values(["month_index", "category_id"]).itertuples():
            month_index = int(row.month_index)
            rows.append({"month": f"{2024 + (month_index - 1) // 12}-{(month_index - 1) % 12 + 1:02d}", "category_id": int(row.category_id), "category_name": self.category_names[int(row.category_id)], "spend_rub": float(row.gross_spend_rub), "source": "observed"})
        return self._remember_rows(self._history_cache, uid, rows)
