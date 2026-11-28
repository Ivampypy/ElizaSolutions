"""Real-source planning and scoring using the supplied CatBoost hurdle model.

No generated cohort, fabricated history, response formula, or model fallback.
The default portfolio reproduces notebook 05; reduced budgets rerun its MILP.
"""
from __future__ import annotations

import copy
import math
import os
from pathlib import Path
import threading

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

try:
    from .contracts import (MONTHS, MONTH_INDICES, SCHEMA_VERSION, ServiceError,
                            CustomerPath, ModelRequest, ObservedSnapshot, scenario, validate_predictions)
    from .local_model import LocalCatBoostPredictor
    from .real_data import RealDataRepository
except ImportError:
    from contracts import (MONTHS, MONTH_INDICES, SCHEMA_VERSION, ServiceError,
                           CustomerPath, ModelRequest, ObservedSnapshot, scenario, validate_predictions)
    from local_model import LocalCatBoostPredictor
    from real_data import RealDataRepository

TURNOVER_WEIGHT = 0.005  # Exact objective from notebook 05; not the unrelated rule lambda.
KEYS = ["user_id", "month_index", "category_id", "rate_pct"]


def money(value):
    return round(float(value), 2)


def optimize(candidates, limit, max_categories=3):
    """Select whole policies with notebook 05's objective and constraints."""
    if candidates.empty:
        return candidates.copy()
    frame = candidates.copy()
    frame["score"] = frame["profit_proxy_rub"] + TURNOVER_WEIGHT * frame["incremental_spend_rub"]
    frame = frame.loc[frame["score"].gt(0)].reset_index(drop=True)
    if frame.empty:
        return frame.drop(columns="score")
    n = len(frame)
    constraints, bounds = [frame["nominal_cost_rub"].to_numpy()], [limit * .999999]
    for _, group in frame.groupby(["segment_id", "category_id"]):
        row = np.zeros(n); row[group.index] = 1
        constraints.append(row); bounds.append(1)
    for _, group in frame.groupby("segment_id"):
        row = np.zeros(n); row[group.index] = 1
        constraints.append(row); bounds.append(max_categories)
    result = milp(-frame["score"].to_numpy(), integrality=np.ones(n), bounds=Bounds(0, 1),
                  constraints=LinearConstraint(np.array(constraints), -np.inf, np.array(bounds)),
                  options={"time_limit": 30})
    if not result.success:
        raise ServiceError("The real-data budget optimization did not converge", 503)
    return frame.loc[result.x > .5].drop(columns="score").reset_index(drop=True)


class DashboardService:
    def __init__(self, project_root=None, *, repository=None, predictor=None):
        root = Path(project_root or os.getenv("DASHBOARD_PROJECT_ROOT") or Path(__file__).resolve().parents[2])
        self.project_root = root.resolve()
        try:
            self.repository = repository or RealDataRepository(self.project_root)
            self.predictor = predictor or LocalCatBoostPredictor(self.project_root)
            self.observed = ObservedSnapshot.model_validate(self.repository.observed).model_dump(mode="json")
        except ServiceError:
            raise
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise ServiceError("Real source data or model artifacts are unavailable or inconsistent", 503) from error
        self.model_version = self.predictor.model_version
        self.feature_columns = self.predictor.feature_columns
        self.trained_ids = set(self.predictor.trained_ids)
        self.unseen_ids = set(self.predictor.unseen_ids)
        self.catalog = {c["id"]: c for c in self.observed["categories"]}
        self.eligible = [c for c in self.catalog.values() if c["eligible"]]
        self._customer_map = {int(c["user_id"]): dict(c) for c in self.repository.customers}
        self._lock = threading.RLock()
        self._customer_cache = {}
        self._dashboard_cache = {}
        self._members = pd.DataFrame([{"user_id": uid, "segment_id": str(c["segment_id"]),
                                       "segment_name": c["segment_name"]} for uid, c in self._customer_map.items()])
        joined = self.repository.policy_forecast.merge(self._members, on="user_id", validate="many_to_one")
        self._group_candidates = joined.groupby(["segment_id", "segment_name", "category_id", "rate_pct"], as_index=False).agg(
            customers=("user_id", "nunique"), incremental_spend_rub=("incremental_3m_spend_rub", "sum"),
            predicted_payout_rub=("expected_3m_payout_rub", "sum"), profit_proxy_rub=("expected_net_profit_rub", "sum"),
            nominal_cost_rub=("nominal_cashback_cost_horizon_rub", "sum"))

    def meta(self):
        return {"schema_version": SCHEMA_VERSION, "mode": "live", "model_version": self.model_version,
                "months": MONTHS, "feature_cutoff_month": 21, "scoring_mode": "live"}

    def model(self):
        prep = self.observed["model_preparation"]
        return {"status": "connected", "mode": "live", "model_version": self.model_version,
                "provenance": copy.deepcopy(self.predictor.artifact_provenance),
                "data_splits": copy.deepcopy(self.predictor.split_summary),
                "architecture": "CatBoost two-stage hurdle: purchase probability × positive-spend regression",
                "metrics": copy.deepcopy(self.predictor.metrics), "training_membership_verified": True,
                "feature_columns": self.feature_columns, "periods": prep["periods"],
                "validation_checks": prep["validations_passed"],
                "notes": list(self.predictor.notes) + [
                    "The original notebook temporal split is used. Test rows are unseen observations; customer IDs can also appear in the training period.",
                    "Fitted segment assignments come from customer_segments.csv. No serialized clustering pipeline is supplied for new customers.",
                    "Default offers reproduce segment_offers_summary.csv and submission.csv; reduced budgets rerun notebook 05's MILP on saved model forecasts.",
                    "Optimizer objective is conditional profit proxy + 0.005 × forecast spending difference, exactly as notebook 05. This is not the 0.3 client-value coefficient in offer_rules.json.",
                    "Forecast spend at a rate minus forecast spend at zero is a conditional model contrast, not demonstrated causal uplift.",
                    "Partner funding is not supplied; the margin-minus-payout financial metric is conditional on no partner contribution.",
                    "The model was evaluated on one-step historical months; frozen-cutoff October–December forecasts are a multi-step extrapolation without observed outcomes."]}

    def customers(self, unseen_only=False, split=None):
        if not isinstance(unseen_only, bool):
            raise ServiceError("unseen_only must be a boolean")
        if split is not None and split not in self.predictor.split_ids:
            raise ServiceError("Unknown data split", 422)
        return [{**copy.deepcopy(c), "name": f"Customer {uid}", "segment_id": str(c["segment_id"]),
                 "membership_status": "trained" if uid in self.trained_ids else ("verified_unseen" if uid in self.unseen_ids else "unknown"), "source": "observed"}
                for uid, c in self._customer_map.items() if (not unseen_only or uid in self.unseen_ids) and (split is None or uid in self.predictor.split_ids[split])]

    def _get_customer(self, customer_id, require_unseen=False):
        try:
            uid = CustomerPath(customer_id=customer_id).customer_id
        except ValueError:
            raise ServiceError("customer_id must be a nonnegative integer", 422) from None
        customer = next((c for c in self.customers() if c["user_id"] == uid), None)
        if customer is None:
            raise ServiceError("Customer is not present in the supplied source data", 404)
        if require_unseen and uid not in self.unseen_ids:
            raise ServiceError("The original model has a temporal test split, not an unseen-customer identity holdout", 409)
        return customer

    def _membership(self, uid):
        if uid in self.unseen_ids:
            return {"status": "verified_unseen", "verified": True,
                    "reason": "Customer belongs to the verified customer-level holdout and was excluded from both model fitting and early stopping."}
        if uid in self.trained_ids:
            return {"status": "trained", "verified": True,
                    "reason": "Customer has training-period observations and separate held-out test observations from August–September 2025. The test rows were not used for fitting or early stopping."}
        return {"status": "unknown", "verified": False,
                "reason": "Customer training membership is not verified by the loaded model bundle."}

    def customer(self, customer_id):
        customer = self._get_customer(customer_id)
        return {"customer": customer, "features": {k: v for k, v in customer.items() if k.startswith("organic_")},
                "history": copy.deepcopy(self.repository.customer_history(customer["user_id"])),
                "membership": self._membership(customer["user_id"])}

    def _infer(self, frame):
        frame = frame.copy()
        for column, value in [("policy_start_month", 22), ("policy_end_month", 24), ("policy_duration_months", 3)]:
            frame[column] = value
        for month in range(1, 4):
            frame[f"candidate_policy_month_{month}_rate_pct"] = frame["rate_pct"]
        rows = frame.astype(object).where(pd.notna(frame), None).to_dict(orient="records")
        try:
            request = ModelRequest(model_version=self.model_version, rows=rows)
        except ValueError as error:
            raise ServiceError("Prepared inference inputs do not satisfy the Pydantic model contract", 503) from error
        rows = request.model_dump(mode="json")["rows"]
        output = self.predictor.predict(rows)
        result = validate_predictions({"model_version": self.model_version, "predictions": output}, rows, self.model_version)
        return pd.DataFrame(result)

    def _customer_predictions(self, uid):
        if uid in self._customer_cache:
            return self._customer_cache[uid]
        frame = pd.DataFrame(self.repository.inference_rows(uid))
        expected = {(uid, m, c["id"], r) for m in MONTH_INDICES for c in self.eligible for r in [0] + c["allowed_rates_pct"]}
        actual = set(frame[KEYS].itertuples(index=False, name=None)) if not frame.empty else set()
        if actual != expected or len(frame) != len(expected):
            raise ServiceError("Source inference candidates are incomplete or duplicated", 503)
        predicted = self._infer(frame)
        if len(self._customer_cache) >= 128:
            self._customer_cache.pop(next(iter(self._customer_cache)))
        self._customer_cache[uid] = (frame, predicted)
        return frame, predicted

    def _select_groups(self, budget_pct):
        if budget_pct == 100:
            selection = self.repository.segment_offers[["segment_id", "category_id", "rate_pct"]].copy()
            selection["segment_id"] = selection["segment_id"].astype(str)
            return self._group_candidates.merge(selection, on=["segment_id", "category_id", "rate_pct"], validate="one_to_one")
        return optimize(self._group_candidates, self.observed["budget"]["cap_rub"] * budget_pct / 100)

    def _monthly_group_offers(self, selected):
        if selected.empty:
            return []
        policy = self._members.merge(selected[["segment_id", "category_id", "rate_pct"]], on="segment_id")
        policy = policy[["user_id", "category_id", "rate_pct"]]
        zero = policy.assign(rate_pct=0)
        requested = pd.concat([policy, zero], ignore_index=True).drop_duplicates()
        frame = self.repository.inference_frame.merge(requested, on=["user_id", "category_id", "rate_pct"], validate="many_to_one")
        if len(frame) != len(requested) * 3:
            raise ServiceError("Source inference is missing selected group policies", 503)
        predictions = self._infer(frame)
        zero = predictions.loc[predictions.rate_pct.eq(0), ["user_id", "month_index", "category_id", "expected_spend_rub"]]
        zero = zero.rename(columns={"expected_spend_rub": "baseline_spend_rub"})
        offered = predictions.loc[predictions.rate_pct.gt(0)].merge(zero, on=["user_id", "month_index", "category_id"], validate="many_to_one")
        offered = offered.merge(frame[KEYS + ["official_organic_mean_category_spend_rub"]], on=KEYS, validate="one_to_one")
        offered = offered.merge(self._members, on="user_id", validate="many_to_one")
        offered["incremental_spend_rub"] = offered.expected_spend_rub - offered.baseline_spend_rub
        offered["nominal_cost_rub"] = offered.official_organic_mean_category_spend_rub * offered.rate_pct / 100
        offered["predicted_payout_rub"] = offered.expected_spend_rub * offered.rate_pct / 100
        offered["incremental_revenue_rub"] = offered.incremental_spend_rub * offered.category_id.map({k: c["margin"] for k, c in self.catalog.items()})
        offered["profit_proxy_rub"] = offered.incremental_revenue_rub - offered.predicted_payout_rub
        grouped = offered.groupby(["segment_id", "segment_name", "category_id", "rate_pct", "month_index"], as_index=False).agg(
            customers=("user_id", "nunique"), baseline_spend_rub=("baseline_spend_rub", "sum"),
            organic_baseline_spend_rub=("official_organic_mean_category_spend_rub", "sum"),
            predicted_spend_rub=("expected_spend_rub", "sum"), incremental_spend_rub=("incremental_spend_rub", "sum"),
            nominal_cost_rub=("nominal_cost_rub", "sum"), predicted_payout_rub=("predicted_payout_rub", "sum"),
            incremental_revenue_rub=("incremental_revenue_rub", "sum"), profit_proxy_rub=("profit_proxy_rub", "sum"))
        for field in ["incremental_spend_rub", "nominal_cost_rub", "predicted_payout_rub", "profit_proxy_rub"]:
            if not math.isclose(float(grouped[field].sum()), float(selected[field].sum()), abs_tol=.05):
                raise ServiceError("Loaded model predictions do not reconcile with the saved policy forecasts", 503)
        rows = []
        for row in grouped.to_dict(orient="records"):
            row["segment"] = row.pop("segment_name")
            row["month"] = MONTHS[MONTH_INDICES.index(row.pop("month_index"))]
            row["category_name"] = self.catalog[row["category_id"]]["name"]
            row["source"] = "live"
            rows.append(row)
        return rows

    def dashboard(self, budget_pct=100, response_multiplier=1):
        budget_pct, _, _ = scenario(budget_pct, response_multiplier)
        with self._lock:
            if budget_pct not in self._dashboard_cache:
                if len(self._dashboard_cache) >= 16:
                    self._dashboard_cache.pop(next(iter(self._dashboard_cache)))
                self._dashboard_cache[budget_pct] = self._dashboard(budget_pct)
            return copy.deepcopy(self._dashboard_cache[budget_pct])

    def _dashboard(self, budget_pct):
        selected = self._select_groups(budget_pct)
        offers = self._monthly_group_offers(selected)
        cap = self.observed["budget"]["cap_rub"]
        limit = cap * budget_pct / 100
        summary = {key: money(sum(row[key] for row in offers)) for key in
                   ["nominal_cost_rub", "predicted_payout_rub", "incremental_spend_rub", "incremental_revenue_rub", "profit_proxy_rub"]}
        active = set(selected["segment_id"])
        summary.update(budget_cap_rub=cap, budget_limit_rub=money(limit),
                       remaining_budget_rub=money(max(0, limit - summary["nominal_cost_rub"])),
                       customer_count=len(self._customer_map),
                       offered_customer_count=int(self._members.loc[self._members.segment_id.isin(active), "user_id"].nunique()),
                       offer_count=int(selected["customers"].sum()), segment_count=len(active))
        return {"meta": self.meta(), "summary": summary, "offers": offers,
                **{key: copy.deepcopy(self.observed[key]) for key in ["segments", "categories", "monthly", "quality"]},
                "model": self.model(), "observed": copy.deepcopy(self.observed)}

    def predict(self, customer_id, max_categories=3, response_multiplier=1, budget_pct=100, require_unseen=False):
        budget_pct, _, max_categories = scenario(budget_pct, response_multiplier, max_categories)
        if not isinstance(require_unseen, bool):
            raise ServiceError("require_unseen must be a boolean")
        customer = self._get_customer(customer_id, require_unseen)
        uid = customer["user_id"]
        with self._lock:
            frame, predicted = self._customer_predictions(uid)
        response = {(r.month_index, r.category_id, r.rate_pct): r.expected_spend_rub for r in predicted.itertuples()}
        bases = frame.loc[frame.month_index.eq(22) & frame.rate_pct.eq(0)].set_index("category_id")["official_organic_mean_category_spend_rub"].to_dict()
        curves, options = [], []
        for cat in self.eligible:
            cid = cat["id"]
            baseline = sum(response[(m, cid, 0)] for m in MONTH_INDICES)
            for rate in [0] + cat["allowed_rates_pct"]:
                forecast = sum(response[(m, cid, rate)] for m in MONTH_INDICES)
                difference = forecast - baseline
                curve = {"category_id": cid, "category_name": cat["name"], "rate_pct": rate,
                         "baseline_monthly_rub": baseline / 3, "predicted_monthly_rub": forecast / 3,
                         "incremental_spend_rub": difference}
                curves.append(curve)
                if rate:
                    payout = forecast * rate / 100
                    options.append({**curve, "segment_id": str(customer["segment_id"]),
                                    "nominal_cost_rub": bases[cid] * rate / 100 * 3,
                                    "predicted_payout_rub": payout, "profit_proxy_rub": difference * cat["margin"] - payout,
                                    "reason": "Selected from trained-model candidate predictions using the supplied optimizer objective, category limits and nominal budget."})
        limit = sum(bases.values()) * 3 * self.observed["budget"]["share"] * budget_pct / 100
        selection = optimize(pd.DataFrame(options), limit, max_categories).drop(columns=["segment_id"], errors="ignore")
        selected = selection.to_dict(orient="records")
        selected_keys = {(r["category_id"], r["rate_pct"]) for r in selected}
        rate_options = []
        for curve in curves:
            predicted_total = curve["predicted_monthly_rub"] * 3
            payout = predicted_total * curve["rate_pct"] / 100
            nominal = bases[curve["category_id"]] * curve["rate_pct"] / 100 * 3
            profit = curve["incremental_spend_rub"] * self.catalog[curve["category_id"]]["margin"] - payout
            rate_options.append({**curve, "nominal_cost_rub": nominal, "predicted_payout_rub": payout,
                                 "profit_proxy_rub": profit,
                                 "objective_score": profit + TURNOVER_WEIGHT * curve["incremental_spend_rub"],
                                 "selected": (curve["category_id"], curve["rate_pct"]) in selected_keys,
                                 "within_preview_allowance": nominal <= limit + 1e-8})
        monthly = [{"month": label,
                    "baseline_spend_rub": sum(response[(month, r["category_id"], 0)] for r in selected),
                    "predicted_spend_rub": sum(response[(month, r["category_id"], r["rate_pct"])] for r in selected)}
                   for month, label in zip(MONTH_INDICES, MONTHS)]
        return {"customer": customer, "source": "live", "model_version": self.model_version,
                "training_membership_verified": True, "membership": self._membership(uid),
                "offers": selected, "curves": curves, "rate_options": rate_options, "monthly": monthly,
                "summary": {**{key: money(sum(row[key] for row in selected)) for key in
                              ["nominal_cost_rub", "predicted_payout_rub", "incremental_spend_rub", "profit_proxy_rub"]},
                            "budget_limit_rub": money(limit)},
                "assumptions": [
                    "This is a preview for a source customer; training membership is explicitly reported. It does not change the saved group campaign.",
                    "Preview nominal allowance is 0.25% × three months × this customer's eligible organic baseline, scaled by the budget control.",
                    "A zero organic baseline has zero nominal budget cost under the supplied rules; predicted cashback payout can still be positive.",
                    "At most three categories use a fixed rate throughout October–December 2025.",
                    "The saved model was trained on a one-step target. Multi-step policy forecasts are extrapolations, not observed outcomes or causal estimates.",
                    "Financial proxy assumes no partner funding. No confidence intervals were supplied."]}
