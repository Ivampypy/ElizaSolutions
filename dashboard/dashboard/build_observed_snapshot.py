#!/usr/bin/env python3
"""Rebuild the dashboard's observed snapshot without modifying source data.

Uses only the Python standard library and streams transactions.csv. All future
forecasts belong to the supplied trained model artifacts; this file exports observed history
and preparation metadata only. Run with --help for input/output overrides.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path


def project_root() -> Path:
    """Find the project root for either a one- or two-level dashboard layout."""
    for candidate in Path(__file__).resolve().parents:
        if (candidate / "prepared_data").is_dir() and (candidate / "data").is_dir():
            return candidate
    return Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(path: Path, delimiter: str = ";") -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def number(value: str | None, integer: bool = False) -> int | float | None:
    if value is None or value == "":
        return None
    result = float(value)
    if not math.isfinite(result):
        return None
    return int(result) if integer else round(result, 6)


def rounded(row: dict) -> dict:
    return {key: round(value, 2) if isinstance(value, float) else value for key, value in row.items()}


def build_snapshot(raw: Path, prepared: Path, models: Path | None = None) -> dict:
    models = models or prepared.parent / "models_artifacts"
    metadata_path = prepared / "feature_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    raw_names = ["users.csv", "cards.csv", "categories.csv", "offers_log.csv", "transactions.csv", "offer_rules.json", "check_submission.py"]
    missing = [name for name in raw_names if not (raw / name).is_file()]
    if missing:
        raise ValueError("Missing raw files: " + ", ".join(missing) + ". Transactions are required to rebuild observed aggregates.")
    hashes = {name: sha256(raw / name) for name in raw_names}
    # Avoid mixing prepared customer/model metadata with a different raw release.
    expected_hashes = metadata.get("source_sha256", {})
    for name, actual_hash in hashes.items():
        if name in expected_hashes and actual_hash != expected_hashes[name]:
            raise ValueError(f"{name} differs from the raw release used by feature_metadata.json; rebuild preparation first.")

    users = read_csv(raw / "users.csv")
    categories = read_csv(raw / "categories.csv")
    cards = read_csv(raw / "cards.csv")
    offers = read_csv(raw / "offers_log.csv")
    rules = json.loads((raw / "offer_rules.json").read_text(encoding="utf-8"))
    cluster_path = models / "customer_segments.csv"
    passport_path = models / "segment_passport.csv"
    clusters = read_csv(cluster_path, delimiter=",")
    passport = read_csv(passport_path, delimiter=",")
    user_ids = {int(user["user_id"]) for user in users}
    if len(user_ids) != len(users):
        raise ValueError("Raw users.csv has duplicate customer IDs")
    cluster_ids = [int(row["user_id"]) for row in clusters]
    if len(set(cluster_ids)) != len(cluster_ids) or set(cluster_ids) != user_ids:
        raise ValueError("Fitted cluster assignments must cover each source customer exactly once")
    segment_by_user = {int(row["user_id"]): str(int(row["segment_id"])) for row in clusters}
    names_by_segment = {}
    for row in clusters:
        sid = str(int(row["segment_id"]))
        if sid in names_by_segment and names_by_segment[sid] != row["segment_name"]:
            raise ValueError("A fitted segment ID has conflicting names")
        names_by_segment[sid] = row["segment_name"]
    counts_by_segment = Counter(segment_by_user.values())
    if len(passport) != len(counts_by_segment):
        raise ValueError("Segment passport does not cover all fitted clusters")
    for row in passport:
        sid = str(int(row["segment_id"]))
        if counts_by_segment.get(sid) != int(row["clients_count"]) or names_by_segment.get(sid) != row["segment_name"]:
            raise ValueError("Segment passport disagrees with customer assignments")
    join_year_by_user = {int(user["user_id"]): int(user["client_since_year"]) for user in users}
    user_ids = set(segment_by_user)
    eligible = {int(category["category_id"]) for category in categories if category["eligible"] == "1"}
    months = defaultdict(lambda: dict(transaction_count=0, gross_purchase_rub=0.0, refund_rub=0.0, successful_purchase_rub=0.0, failed_transaction_count=0, cashback_rub=0.0, active=set()))
    category_spend = defaultdict(lambda: dict(gross_purchase_rub=0.0, organic_positive_spend_rub=0.0, successful_purchase_rub=0.0, refund_rub=0.0, transaction_count=0))
    segment_category_spend = defaultdict(float)
    organic_by_user = defaultdict(float)
    active_users = set()
    error_codes, channels = Counter(), Counter()
    transaction_count = successful_count = before_join_year_count = 0
    earliest = latest = None

    with (raw / "transactions.csv").open(encoding="utf-8-sig", newline="") as stream:
        for tx in csv.DictReader(stream, delimiter=";"):
            transaction_count += 1
            uid = int(tx["user_id"])
            if uid not in user_ids:
                raise ValueError(f"Transaction refers to unknown customer {uid}")
            active_users.add(uid)
            timestamp = tx["ts"]
            month = timestamp[:7]
            amount = float(tx["amount_rub"])
            category_id = int(float(tx["category_id"]))
            error = tx.get("error", "").strip()
            success = not error
            monthly = months[month]
            monthly["transaction_count"] += 1
            monthly["active"].add(uid)
            monthly["gross_purchase_rub"] += max(amount, 0)
            monthly["refund_rub"] += max(-amount, 0)
            monthly["failed_transaction_count"] += bool(error)
            monthly["cashback_rub"] += float(tx.get("cashback_rub") or 0)
            category = category_spend[category_id]
            category["gross_purchase_rub"] += max(amount, 0)
            category["refund_rub"] += max(-amount, 0)
            category["transaction_count"] += 1
            if success:
                successful_count += 1
                monthly["successful_purchase_rub"] += max(amount, 0)
                category["successful_purchase_rub"] += max(amount, 0)
            else:
                error_codes[error] += 1
            channels[tx["channel"]] += 1
            before_join_year_count += int(timestamp[:4]) < join_year_by_user[uid]
            # Mirrors check_submission.py exactly: no error filter, no refunds.
            if timestamp < "2025-01-01" and amount > 0 and category_id in eligible:
                category["organic_positive_spend_rub"] += amount
                segment_category_spend[(segment_by_user[uid], category_id)] += amount
                organic_by_user[uid] += amount
            earliest = timestamp if earliest is None else min(earliest, timestamp)
            latest = timestamp if latest is None else max(latest, timestamp)

    organic_total = sum(organic_by_user.values())
    horizon = rules["evaluation_horizon_months"]
    budget = rules["budget_share_of_organic_spend"] * horizon * organic_total / 12
    official_budget = metadata.get("official_nominal_budget_rub")
    if official_budget is not None and not math.isclose(budget, official_budget, abs_tol=0.001):
        raise ValueError("Computed nominal budget does not match feature_metadata.json")

    category_rows = []
    for category in categories:
        category_id = int(category["category_id"])
        aggregate = category_spend[category_id]
        category_rows.append(dict(id=category_id, slug=category["slug"], name=category["name"], eligible=category["eligible"] == "1", margin=float(category["m_c"]), max_rate_pct=int(category["r_max_pct"]), allowed_rates_pct=[rate for rate in rules["rate_grid_pct"] if rate <= int(category["r_max_pct"])], organic_monthly_spend_rub=round(aggregate["organic_positive_spend_rub"] / 12, 2), **rounded(aggregate)))
    monthly_rows = []
    for month, aggregate in sorted(months.items()):
        aggregate["active_customers"] = len(aggregate.pop("active"))
        monthly_rows.append(dict(month=month, period="organic" if month < "2025-01" else "campaign", **rounded(aggregate)))

    customers_path = prepared / "customer_features.csv"
    customer_hash = sha256(customers_path)
    expected_customer_hash = metadata["datasets"]["customer_features"].get("csv_sha256")
    if expected_customer_hash and customer_hash != expected_customer_hash:
        raise ValueError("customer_features.csv does not match feature_metadata.json")
    organic_fields = ["organic_mean_total_spend_rub", "organic_purchase_count", "organic_active_months", "organic_category_diversity", "organic_average_ticket_rub", "organic_cold_start", "organic_channel_share_online"]
    integer_fields = {"organic_purchase_count", "organic_active_months", "organic_category_diversity", "organic_cold_start"}
    customers = [dict(user_id=int(row["user_id"]), bank_segment=row["snapshot_segment"], age=int(row["age_at_organic_end_years_approx"]), home_city=row["snapshot_home_city"], income_rub_year=number(row["snapshot_income_rub_year"]), **{key: number(row[key], key in integer_fields) for key in organic_fields}) for row in read_csv(customers_path, delimiter=",")]
    if {customer["user_id"] for customer in customers} != user_ids or len(customers) != len(users):
        raise ValueError("Prepared customers are not a complete unique copy of the raw customer universe")
    for customer in customers:
        customer["segment_id"] = segment_by_user[customer["user_id"]]
        customer["segment_name"] = names_by_segment[customer["segment_id"]]
    segment_counts = Counter(segment_by_user.values())
    rate_counts = Counter(float(offer["rate_pct"]) for offer in offers)
    offer_month_counts = Counter(offer["month"] for offer in offers)
    card_counts = Counter(int(card["user_id"]) for card in cards)
    card_disagreements = sum(int(user["num_cards"]) != card_counts[int(user["user_id"])] for user in users)

    result = {
        "schema_version": "1.0",
        "provenance": {
            "kind": "observed",
            "description": "Aggregates of supplied source CSVs; no model predictions. Frozen history ends September 2025.",
            "source_directory": "raw-data",
            "files": [{"name": name, "size_bytes": (raw / name).stat().st_size} for name in raw_names],
            "source_sha256": {**hashes, "models_artifacts/customer_segments.csv": sha256(cluster_path), "models_artifacts/segment_passport.csv": sha256(passport_path)},
            "transaction_window": {"start": earliest, "end": latest},
            "spend_definitions": {
                "gross_purchase_rub": "Sum of positive transaction amounts, including records with error text.",
                "successful_purchase_rub": "Sum of positive transaction amounts where error is empty.",
                "refund_rub": "Absolute sum of negative transaction amounts.",
                "organic_monthly_spend_rub": "Validator-compatible positive eligible-category spend before 2025-01-01 divided by 12; error rows are included as in check_submission.py.",
            },
        },
        "population": {"customers": len(users), "customers_with_transactions": len(active_users), "cold_start_customers": len(user_ids - active_users), "organic_cold_start_customers": sum(customer["organic_cold_start"] == 1 for customer in customers), "cards": len(cards), "transaction_count": transaction_count, "successful_transaction_count": successful_count, "failed_transaction_count": transaction_count - successful_count, "eligible_categories": len(eligible), "total_categories": len(categories), "app_users": sum(user["uses_app"] == "1" for user in users), "push_opt_in_customers": sum(user["push_opt_in"] == "1" for user in users)},
        "budget": {"cap_rub": round(budget, 2), "organic_annual_eligible_spend_rub": round(organic_total, 2), "organic_monthly_eligible_spend_rub": round(organic_total / 12, 2), "horizon_months": horizon, "share": rules["budget_share_of_organic_spend"], "definition": rules["budget_definition"], "source": "check_submission.py / offer_rules.json"},
        "rules": rules,
        "categories": category_rows,
        "segments": [{"id": segment, "name": names_by_segment[segment], "customers": count, "organic_monthly_spend_rub": round(sum(value for (label, _), value in segment_category_spend.items() if label == segment) / 12, 2), "categories": [{"category_id": category_id, "organic_monthly_spend_rub": round(segment_category_spend[(segment, category_id)] / 12, 2)} for category_id in sorted(eligible)], "source": "models_artifacts/customer_segments.csv", "is_trained_cluster": True} for segment, count in sorted(segment_counts.items())],
        "monthly": monthly_rows,
        "campaigns": {"historical_offers": len(offers), "offered_customers": len({offer["user_id"] for offer in offers}), "by_month": [{"month": month, "offers": count} for month, count in sorted(offer_month_counts.items())], "by_rate": [{"rate_pct": rate, "offers": count} for rate, count in sorted(rate_counts.items())]},
        "quality": {
            "error_codes": dict(error_codes), "channels": dict(channels),
            "limitations": ["partner_share is absent in supplied categories.csv; partner contributions cannot be verified.", "Customer bank_segment remains an undated profile label; dashboard groups use supplied fitted cluster assignments.", "Future Oct-Dec 2025 outcomes are unavailable; supplied trained-model forecasts are predictions, not realized outcomes.", "Historical campaign differences are descriptive and do not establish causal effects.", "offers_log.csv has month values YYYY-MM, despite the dictionary describing month_index.", "transactions.csv includes cashback_rub, absent from the documented transaction schema.", "Customer age is approximate at December 2024, while income/city/bank group are undated descriptive snapshots excluded from primary model inputs.", "Organic cold-start means no error-free positive purchases in 2024; distinct from no transactions in the full supplied history."],
            "findings": [
                {"issue": "transactions_before_client_since_year", "affected_count": before_join_year_count, "meaning": "Historical joining-year profile fields are unreliable; tenure excluded from inputs.", "source": "users.csv / transactions.csv"},
                {"issue": "profile_card_count_disagreement", "affected_count": card_disagreements, "meaning": "Profile snapshot card count disagrees with cards file; omitted from compact baseline.", "source": "users.csv / cards.csv"},
                {"issue": "missing_partner_share", "affected_count": sum(not category.get("partner_share") for category in categories), "meaning": "No verified partner funding; never substitute zero funding as an observed fact.", "source": "categories.csv"},
                {"issue": "untimed_mutable_profiles", "affected_count": len(users), "meaning": "Income, bank segment, location and mutable profiles excluded from predictive and clustering allowlists.", "source": "feature_metadata.json feature_availability_assumptions"},
            ],
        },
        "customers": customers,
        "customer_contract": {"source": "prepared_data/customer_features.csv", "source_sha256": customer_hash, "bank_segment": "Undated supplied bank snapshot; descriptive only, not a fitted cluster and excluded from model inputs.", "age": "Approximate age at December 2024 organic-window end, not current age.", "home_city_and_income": "Undated snapshots for descriptive display only; excluded from primary model and segmentation inputs.", "cohort": "Source customers; no claim these IDs were excluded from training. Historical train/test are separated by time, not customer ID.", "organic_features": "Prepared leakage-safe 2024 features, error-free positive purchases; separate from validator-compatible budget baseline, which includes positive error rows."},
        "model_preparation": {"status": "trained_model_artifacts_available", "primary_target_column": metadata["primary_target_column"], "target_definition": "Error-free positive target-month purchase spend in RUB; operational measure, not verified settlement.", "auxiliary_target_columns": metadata["auxiliary_target_columns"], "feature_count": len(metadata["model_feature_columns"]), "feature_columns": metadata["model_feature_columns"], "segmentation_feature_count": len(metadata["segmentation_feature_columns"]), "periods": metadata["periods"], "datasets": {name: {"file": value["file"], "rows": value["shape"][0], "columns": value["shape"][1], "csv_sha256": value["csv_sha256"]} for name, value in metadata["datasets"].items()}, "validation_count": len(metadata["validation_results"]), "validations_passed": sum(value["passed"] for value in metadata["validation_results"]), "validation_results": metadata["validation_results"], "validation_scope": "Data and feature preparation only; these checks do not validate a trained prediction model.", "inference_contract": metadata["inference_contract"], "causal_limitations": metadata["causal_limitations"], "source": "prepared_data/feature_metadata.json", "source_sha256": sha256(metadata_path)},
    }
    if sum(month["transaction_count"] for month in monthly_rows) != transaction_count:
        raise ValueError("Monthly transaction counts do not reconcile")
    if sum(segment["customers"] for segment in result["segments"]) != len(users):
        raise ValueError("Segment customer counts do not reconcile")
    return result


def main() -> None:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-data-dir", type=Path, default=root / "data" / "raw")
    parser.add_argument("--prepared-data-dir", type=Path, default=root / "prepared_data")
    parser.add_argument("--models-dir", type=Path, default=root / "models_artifacts")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "data" / "observed.json")
    args = parser.parse_args()
    try:
        result = build_snapshot(args.raw_data_dir, args.prepared_data_dir, args.models_dir)
        output = args.output.resolve()
        # Refuse to overwrite any of the input files, even via a symlink.
        if any(output == path.resolve() for folder in [args.raw_data_dir, args.prepared_data_dir, args.models_dir] for path in folder.glob("*")):
            parser.error("--output must not overwrite a raw or prepared input file")
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(output.name + ".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temporary.replace(output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Snapshot build failed: {error}\n")
    print(f"Built {output.name}: {result['population']['customers']:,} customers, {result['population']['transaction_count']:,} transactions, nominal budget RUB {result['budget']['cap_rub']:,.2f}")


if __name__ == "__main__":
    main()
