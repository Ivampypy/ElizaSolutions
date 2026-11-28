# Cashback planner

A local Streamlit dashboard and JSON API for the ElizaSolutions cashback case. The default service loads the supplied fitted CatBoost hurdle model, actual prepared customer features, historical spending, fitted customer segments, and optimized campaign artifacts. Forecasts are computed by the trained model; missing or inconsistent sources cause an error.

## Docker

From the repository root, run `docker compose up --build -d --wait`. This starts the original-model API and dashboard with read-only source/model mounts. Open http://127.0.0.1:8501. Optional settings are in `.env.example`; full instructions and verification are in [DOCKER.md](docs/DOCKER.md).

## Run

From the repository root, in your project Python environment:

```sh
python -m pip install -r dashboard/requirements.txt
python dashboard/dashboard/run_dashboard.py
```

Open [the dashboard](http://127.0.0.1:8501). The launcher starts the API on port 8000 and Streamlit on port 8501; Ctrl+C stops both. Override occupied ports with `--port` and `--api-port`. Both bind to loopback.

The checkout must contain the matching `data/raw`, `data/processed`, `prepared_data`, `models_artifacts`, `notebooks`, and `submission.csv` release. If `data/raw/transactions.csv` is a symlink, its original target must be accessible. The snapshot alone is insufficient: runtime checks source fingerprints and loads canonical inference rows and fitted artifacts.

Run the interface with the embedded service:

```sh
cd dashboard
python -m streamlit run dashboard/app.py
```

Or start the API separately, then connect Streamlit:

```sh
python dashboard/dashboard/api.py --port 8000
DASHBOARD_API_URL=http://127.0.0.1:8000 python -m streamlit run dashboard/dashboard/app.py
```

`DASHBOARD_PROJECT_ROOT=/absolute/path/to/checkout` selects another matching project release. No external prediction server or hand-written training manifest is required. The API is a local development service.

## Interface settings / Настройки интерфейса

Edit `dashboard/config.toml`. Current defaults are Russian, `T-Bank`, light mode, and presentation view (`dev_mode = false`). RU/EN changes visible labels, tables, charts and explanations; API keys remain English.

For a dark presentation:

```toml
dev_mode = false
default_language = "ru"
default_theme = "Indigo"
color_mode = "dark"
show_language_switcher = true
```

`T-Bank`, `Swiss red`, `Green`, and `Indigo` support independent `light`/`dark` modes. `T-Bank dark` remains a compatibility alias. Set titles, subtitles, initial budget, page width and spacing in the same file. There is no response-sensitivity setting: real model predictions are not multiplied by a scenario coefficient.

Режим презентации скрывает выбор темы и технические подробности. В `[presentation]` можно отдельно включить бюджетные настройки, раздел модели и историю клиента. `DASHBOARD_DEV_MODE=true` включает режим разработки; `DASHBOARD_CONFIG_PATH` выбирает другой TOML. Настройки перечитываются при обновлении страницы. Обычные HTML-таблицы включены по умолчанию; интерактивные таблицы доступны через `show_interactive_tables = true` в режиме разработки.

## Data and forecasts

The dashboard loads the original colleague's model from `models_artifacts/`. His temporal split is unchanged: train January–May 2025 (168,850 rows), validation June–July (67,540, early stopping), and test August–September (67,540, final evaluation). The customer page defaults to customers in that actual test split. These are held-out observations, with customer IDs also present in earlier periods.

Original hurdle test MAE is RUB 914.14, RMSE RUB 2,340.32, and calibration ratio 0.9522. The source dataset contains 1,535 customers, six fitted groups and observed history through September 2025. Future forecasts cover October–December 2025.

The original selected plan has 18 segment policies / 4,605 customer offers: nominal budget use RUB 97,478.71, predicted spending difference RUB 5,826,834.38, expected payout RUB 189,974.39 and conditional profit proxy RUB 62,128.55. Original selected group rates are 1% and 2%. Every permitted rate is scored; the rate-comparison table also shows higher-rate alternatives and their costs.

## Economic rules

- At most three eligible categories; category/rate choices are identical within each fitted segment and remain fixed across the three months.
- Rates are `[1, 2, 3, 5, 7, 10]`, subject to category-specific maxima.
- Official nominal baseline is 2024 positive eligible-category spending divided by twelve, including error-flagged positives and excluding refunds, matching `check_submission.py`. The spending target and displayed customer history separately use error-free positive purchases.
- Quarter nominal cost is `3 × official_monthly_baseline × rate_pct / 100`, counted once per customer/category policy. The official cap is **RUB 383,128.15** (`0.0025 × 3 × eligible organic monthly spend`).
- Expected cashback payout is `predicted_spend × rate_pct / 100`; it is different from nominal budget consumption. Cold-start policies can have zero nominal cost and positive predicted payout.
- Conditional profit proxy is `model_spending_difference × category_margin − predicted_payout`. Partner funding is absent from the catalog; this formula assumes no partner contribution.
- Notebook 05's objective is `conditional_profit_proxy + 0.005 × model_spending_difference`. The separate `lambda_client_value_weight = 0.3` in the rules is preserved as source metadata and is not used by that optimizer.

Single-customer previews have a local nominal allowance and do not modify or reserve budget in the saved segment plan.

## Refresh and verify

Rebuild only the derived snapshot after updating a consistent source release:

```sh
python dashboard/dashboard/build_observed_snapshot.py \
  --raw-data-dir data/raw --prepared-data-dir prepared_data \
  --models-dir models_artifacts
```

The builder streams transactions, verifies preparation hashes, joins the actual fitted clusters, and writes `dashboard/dashboard/data/observed.json`. It does not retrain models or modify raw data, notebooks, fitted artifacts, or the submitted policy. Restart the service after changing source files to refresh loaded models and caches.

Run checks using the same environment as the application:

```sh
python -m unittest discover -s dashboard/dashboard -p 'test_*.py' -v
```

For a fresh clone, follow the shared [training workflow](../README.md). The original model and forecast exports are loaded directly from `models_artifacts/`.

See [API reference](docs/API.md) for routes and typed contracts, and [integration record](docs/REAL_MODEL_INTEGRATION.md) for the source graph, implementation steps, verification status, and limitations.
