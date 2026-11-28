"""Check the running Docker stack with actual model inference; no extra dependencies."""
from __future__ import annotations

import argparse
import json
from urllib.request import Request, urlopen


def get_json(url, body=None):
    request = Request(url, data=json.dumps(body).encode() if body is not None else None,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        payload = json.load(response)
    if payload.get("schema_version") != "1.0" or "data" not in payload:
        raise RuntimeError("Unexpected API envelope")
    return payload["data"]


def check(api_url, dashboard_url):
    base = api_url.rstrip("/") + "/api/v1"
    model = get_json(base + "/model")
    if model["status"] != "connected" or model["mode"] != "live":
        raise RuntimeError("Original model is not connected")
    splits = {row["name"]: row for row in model["data_splits"]}
    if splits["test"]["used_for_fitting"] or splits["test"]["used_for_model_selection"]:
        raise RuntimeError("Temporal test observations must be held out")
    dashboard = get_json(base + "/dashboard")
    summary = dashboard["summary"]
    if summary["nominal_cost_rub"] > summary["budget_limit_rub"] + .01:
        raise RuntimeError("Portfolio exceeds nominal budget")
    customers = get_json(base + "/customers?split=test")
    if not customers:
        raise RuntimeError("Temporal test cohort is empty")
    uid = customers[0]["user_id"]
    prediction = get_json(base + f"/customers/{uid}/predict", {})
    if prediction["source"] != "live" or not prediction["rate_options"]:
        raise RuntimeError("Trained-model rate options were not returned")
    with urlopen(dashboard_url.rstrip("/") + "/_stcore/health", timeout=15) as response:
        if response.read().decode().strip() != "ok":
            raise RuntimeError("Dashboard health check failed")
    print(json.dumps({"model": model["model_version"], "test_rows": splits["test"]["rows"],
                      "test_customers": len(customers), "nominal_cost_rub": summary["nominal_cost_rub"],
                      "prediction_customer": uid, "recommended_rates_pct": [r["rate_pct"] for r in prediction["offers"]],
                      "status": "ok"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--dashboard-url", default="http://127.0.0.1:8501")
    args = parser.parse_args()
    check(args.api_url, args.dashboard_url)
