# ElizaSolutions

The dashboard uses the colleague's original fitted CatBoost hurdle model, prepared data, temporal split and optimized policy exports. The original modeling and optimization notebooks are restored unchanged.

## Original split

The first code cell of `notebooks/03_modeling_and_uplift.ipynb` filters `prepared_data/training_data.csv` by `data_split`:

| Split | Rows | Period | Use |
| --- | ---: | --- | --- |
| `train` | 168,850 | Jan–May 2025 | Fit model trees |
| `validation` | 67,540 | Jun–Jul 2025 | Early stopping |
| `test` | 67,540 | Aug–Sep 2025 | Final evaluation only |

The dashboard defaults to customers represented in `df_test`. Test observations are held out from fitting and early stopping; customer IDs can occur in earlier periods. No additional customer-level split or retrained substitute is active.

## Run with Docker

With the matching data and original model artifacts present:

```sh
docker compose up --build -d --wait
```

Dashboard: http://127.0.0.1:8501 · API: http://127.0.0.1:8000/api/v1. Copy `.env.example` to `.env` for alternate ports or an external transactions file. See [Docker instructions](dashboard/docs/DOCKER.md) for data mounts, configuration, health checks and verification.

## Run from a clone

```sh
python -m pip install -r requirements.txt
```

The dataset and generated model binaries are ignored by Git. Supply the original raw data under `data/raw/` (including a usable `transactions.csv`). To reproduce the colleague's artifacts, run notebooks **01 → 02 → 03 → 04 → 05**. To use already supplied matching artifacts, start the dashboard directly:

```sh
python dashboard/dashboard/build_observed_snapshot.py
python dashboard/dashboard/run_dashboard.py
```

Open `http://127.0.0.1:8501`; the API is on port 8000. The API loads the original `models_artifacts/catboost_hurdle_clf.cbm` and `catboost_hurdle_reg.cbm` and original policy CSVs. It never creates mock forecasts or silently falls back to another model.

## Cashback rates

The model scores every category's allowed rate. The colleague's optimizer chooses the recommended rate using conditional profit plus `0.005 × spending growth`; this often favors 1% or 2%. The original saved segment plan contains 10 offers at 1% and 8 at 2%. The UI also exposes forecasts and costs for the other allowed rates, including 3% and 5%, so the recommended rate is not confused with the set of available options.

See [dashboard settings](dashboard/README.md), [Pydantic API](dashboard/docs/API.md), and the [integration and split audit](dashboard/docs/REAL_MODEL_INTEGRATION.md).
