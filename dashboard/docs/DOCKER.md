# Docker

The Compose stack runs the existing API and Streamlit dashboard in separate containers using the **original colleague model, temporal split, data and optimizer**. It does not train a model or generate replacement data.

## Start

From the repository root, with Docker running and the matching project data/model files present:

```sh
docker compose up --build -d --wait
```

- Dashboard: http://127.0.0.1:8501
- API: http://127.0.0.1:8000/api/v1
- Model and temporal split: http://127.0.0.1:8000/api/v1/model

The API must become healthy before the dashboard starts. Initial startup verifies source fingerprints; the first portfolio request also loads inference features and scores the selected policies. Both services run as a non-root user.

## Settings

Defaults work without an `.env` file. To customize them:

```sh
cp .env.example .env
```

Set `DASHBOARD_PORT`, `API_PORT`, `DASHBOARD_DEV_MODE`, or `DASHBOARD_CONFIG_FILE`. For example, to avoid occupied local ports:

```sh
DASHBOARD_PORT=18501 API_PORT=18000 docker compose up -d --wait
```

The dashboard reads the existing `dashboard/config.toml`, mounted read-only. That file controls RU/EN defaults, palette, dark/light mode, presentation details and page width. Compose defaults presentation mode to `DASHBOARD_DEV_MODE=false`; set it to `true` to show development controls.

If transactions live outside the checkout, set the actual host file in `.env`:

```dotenv
TRANSACTIONS_FILE=/absolute/path/to/transactions.csv
```

The raw transaction file is mounted individually into an empty container destination, so the checkout's existing external symlink does not become a broken symlink inside the container. Docker Desktop must be able to read the host file. Paths containing spaces can be quoted in `.env`.

## Data layout

The image contains application code, the original notebooks, configuration and the observed snapshot. Large datasets and model binaries are excluded from the build context and mounted **read-only** at runtime:

- Required raw files: `users.csv`, `cards.csv`, `categories.csv`, `offers_log.csv`, `transactions.csv`, `offer_rules.json`, `check_submission.py`.
- `data/processed/`, including the matching observed customer/month/category panel.
- `prepared_data/`, including the canonical feature metadata, customer features, training and inference CSVs.
- `models_artifacts/`, containing the original CatBoost models and model/segment/policy exports.
- Root `submission.csv` and `dashboard/dashboard/data/observed.json`.

Missing bind sources fail immediately rather than creating empty data directories. Source hash validation remains enabled. A fresh clone still needs the original dataset and matching model artifacts, or the outputs of the existing notebook workflow described in the root README.

The API is reached inside Compose as `http://api:8000`. The dashboard uses that address directly; it does not run a second embedded API. Published ports bind to the host's loopback interface.

## Verify and operate

Run the dependency-free smoke check from the host:

```sh
python docker/smoke_test.py
```

With custom ports:

```sh
python docker/smoke_test.py --api-url http://127.0.0.1:18000 --dashboard-url http://127.0.0.1:18501
```

It checks the original connected model, temporal test flags/cohort, full portfolio computation, budget feasibility, an actual customer prediction with all rate options, and Streamlit health.

```sh
docker compose ps
docker compose logs -f api dashboard
docker compose down
```

Changes to source data, models or the observed snapshot require restarting the API so its loaded sources and caches refresh:

```sh
docker compose restart api dashboard
```

Code/dependency changes require rebuilding the image. Container data mounts do not modify source artifacts.

## Verification performed

Verified on 2026-11-28 with Docker Engine 28.5.1 / Compose 2.40.2 on Linux ARM64:

- `docker compose config --quiet` and the image build passed.
- Both API and dashboard containers are healthy.
- Processes run as UID 10001; all source/config/model mounts are read-only.
- The dashboard container reaches the API through `http://api:8000`.
- The external transactions file is accessible and its original fingerprint validates.
- The smoke check loaded original model `catboost-hurdle-e88b2b13c7885ece`, found 67,540 test rows / 1,535 test-period customers, computed nominal portfolio cost RUB 97,478.71, and scored customer 0 with rates 2%, 2%, 1%.
- A Streamlit AppTest inside the dashboard container rendered the application and performed an actual prediction through the API container without errors.
- `git diff --check` passed.

This machine already has a native application on port 8501. Its ignored local `.env` therefore selects dashboard **18501** and API **18000**; the running Docker preview is http://127.0.0.1:18501. Fresh clones retain the documented 8501/8000 defaults unless overridden.
