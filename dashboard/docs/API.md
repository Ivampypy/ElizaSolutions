# Dashboard API

## Service boundary

`app.py` → `DashboardClient` → embedded `DashboardService` or local HTTP API → `RealDataRepository` + `LocalCatBoostPredictor`.

Both paths use the same real-source service and Pydantic v2 validation. The interface does not read prediction CSVs or load CatBoost models directly. The service loads the local fitted hurdle components; `mode` and prediction `source` are `live`. Here `live` denotes fitted-model inference, not a connection to current bank transactions.

Start the HTTP API from the repository root:

```sh
python dashboard/dashboard/api.py --port 8000
```

The combined launcher uses port 8000; standalone `api.py` defaults to 8765 if `--port` is omitted. Default binding is `127.0.0.1`. Routes below have prefix `/api/v1`.

Successful responses are `{"schema_version":"1.0","data":...}`. Errors are `{"schema_version":"1.0","error":{"message":"..."}}` with a non-200 status.

## Routes

| Method | Route | Result |
| --- | --- | --- |
| GET | `/health` | Process health |
| GET | `/meta` | Schema, fitted-model version, cutoff 21, forecast months |
| GET | `/dashboard?budget_pct=100` | Real source context, six fitted clusters, selected group/month policies and financial totals |
| GET | `/customers` or `/customers?unseen_only=false` | All 1,535 supplied customers, with fitted segment and training membership |
| GET | `/customers?split=test` | Customers represented in the colleague’s 67,540 held-out test observations |
| GET | `/customers?unseen_only=true` | True identity holdout only; empty for the original temporal model |
| GET | `/customers/{id}` | Source profile, organic features, observed January 2024–September 2025 category history and membership evidence |
| POST | `/customers/{id}/predict` | Fitted-model rate curves and feasible individual preview offers |
| GET | `/model` | Model architecture, exported test metrics, feature names, periods, typed model provenance and training evidence |
| GET | `/schema` or `/schemas` | Complete JSON Schema catalog for request/response contracts |

Prediction body, with optional fields shown at their defaults:

```json
{"budget_pct":100,"max_categories":3,"require_unseen":false}
```

`budget_pct` is 0–100; `max_categories` is an integer 1–3; `require_unseen` is a JSON boolean. The legacy `response_multiplier` parameter remains accepted only at **1** on dashboard queries and prediction bodies. Other values are rejected; model outputs are never multiplied to simulate sensitivity. Repeated or unsupported parameters and extra body fields are rejected.

Examples:

```sh
curl 'http://127.0.0.1:8000/api/v1/customers?unseen_only=false'
curl 'http://127.0.0.1:8000/api/v1/customers?unseen_only=true'
curl -X POST 'http://127.0.0.1:8000/api/v1/customers/0/predict' \
  -H 'Content-Type: application/json' \
  -d '{"budget_pct":100,"max_categories":3,"require_unseen":false}'
```

Use `/customers?split=test` for the dashboard's temporal test cohort. It contains 1,535 customer identities represented in the original 67,540 August–September rows. Those rows were not used in fitting or early stopping. The original temporal model has no separate identity holdout, so `unseen_only=true` is empty and `require_unseen=true` rejects source training identities. These safeguards do not change the validity of the held-out test observations.

Input errors return 400/422, unsupported content types 415, and invalid body sizes 413. Request JSON is limited to 16,384 bytes. Missing/inconsistent model or source data and scoring failures return 503 when handled by the service. Client-side invalid responses fail validation. There is no synthetic fallback after a real-source failure.

## Python client

`DashboardClient` reads `DASHBOARD_API_URL` when set, otherwise uses the embedded real-source service. `DASHBOARD_PROJECT_ROOT` locates another matching local release for the embedded service or API process. The HTTP base URL may include `/api/v1`.

```python
from client import DashboardClient

client = DashboardClient(base_url="http://127.0.0.1:8000")
plan = client.dashboard(budget_pct=100)
customers = client.customers(unseen_only=False)
unseen = client.customers(unseen_only=True)  # [] for the supplied release
profile = client.customer(0)
preview = client.predict(0, budget_pct=100, max_categories=3, require_unseen=False)
model = client.model()
```

Client methods return the validated `data` object, with the wire envelope removed. Both embedded and HTTP clients validate nested response structures through the same contracts.

## Prediction contents and interpretation

A prediction includes `customer`, `source`, `model_version`, `membership`, `training_membership_verified`, `offers`, `curves`, `monthly`, `summary`, and `assumptions`.

- `offers` contains at most three distinct eligible categories and their fixed quarter rates, nominal cost, expected payout and conditional profit proxy.
- `curves` contains all feasible rate choices including zero. `baseline_monthly_rub` and `predicted_monthly_rub` are quarter predictions divided by three for an average-month comparison; `incremental_spend_rub` is a quarter total.
- `monthly` contains actual separate model predictions for October, November and December 2025, not a quarter total divided into invented monthly values.
- `membership.status` records customer-identity membership. Original test-period customers have `trained` identities and distinct held-out observations; temporal test selection uses the explicit `split=test` query.
- `summary` contains quarter totals and a local preview allowance: `0.0025 × 3 × customer eligible organic monthly baseline × budget_pct / 100`.

A preview does not update the segment campaign or reserve global budget. An empty selection is valid. Zero organic baseline can produce zero nominal cost while predicted cashback payout remains positive.

The default group plan uses the original colleague's 18 segment policies and 4,605 customer policies. For a reduced budget, the service solves notebook 05's MILP on supplied forecast candidates: maximize `profit_proxy + 0.005 × predicted_spending_difference`, at most one rate per segment/category, at most three categories per segment, with fixed three-month exposure inside the nominal cap. The source rule's separate 0.3 client-value coefficient is not substituted into this objective.

## Model inputs and provenance

`LocalCatBoostPredictor` loads:

- `models_artifacts/catboost_hurdle_clf.cbm`: purchase probability.
- `models_artifacts/catboost_hurdle_reg.cbm`: expected positive spending, clipped below at zero.
- `prepared_data/feature_metadata.json`: exact 33-feature order, categorical features (`gender`, `slug`), target and period contract.

Expected spending is their product, in original rubles. Both CBMs must declare the same ordered features and categorical indices as the metadata. Numeric missing values remain missing for CatBoost's native handling; there is no fabricated future spending or fallback model. `catboost_rmse.cbm` is an exported comparison model, not the default predictor.

Candidate rows come exclusively from `prepared_data/inference_data.csv`: 594,045 rows, 58 columns, all three target months, all 1,535 source customers, all eligible categories and feasible rates plus zero. Keys are `(user_id, month_index, category_id, rate_pct)`. All rows freeze observed history at month 21. A customer has 387 candidates across the quarter. Old encoded `data/processed/inference.parquet` columns are not substituted for this canonical feature schema.

`GET /model` reports the original component hashes, tree counts, 33-feature contract and source training evidence. `data_splits` exposes the exact train/validation/test counts, months and fitting/model-selection flags verified from the prepared CSV. Test observations are disjoint from fitting and early stopping by `(user_id, month_index, category_id)`.

The model version derives from original model and feature-metadata hashes. Source fingerprints, fitted clusters, forecast keys, submission expansion and economics are checked without fallback.

## Pydantic v2 contracts

The shared models are defined in `dashboard/dashboard/contracts.py`. Query/body validation, service responses, HTTP serialization and client parsing use these models. Core records prohibit unknown fields, reject booleans as numbers, validate ranges and nested structures, and reject non-finite values. Missing optional source values serialize as `null`.

`/schema` exposes request models, typed `Envelope[T]` and `ErrorEnvelope`, customer/history/prediction records, `ObservedSnapshot`, `ModelResponse`, `ModelProvenance`, and `TrainingEvidence`. The internal fitted-model boundary also validates `ModelRequest`, candidate keys and policy metadata, and `ModelPredictionResponse`. Predictions must cover every requested key exactly once with finite nonnegative expected spend.

Saved test metrics describe August–September 2025 spending prediction. Model contrasts between a rate and zero require causal and sustained-treatment assumptions; no genuine Qini/AUUC, confidence intervals or realized future policy profit are supplied. See [the integration record](REAL_MODEL_INTEGRATION.md) for the full source graph and limitations.

`rate_options` exposes every category-specific candidate rate, including predicted spending, payout, nominal cost, conditional profit, objective score, selected status and individual-allowance feasibility. Higher rates are not discarded or replaced by 2%; recommendation selection follows the original optimizer objective.
