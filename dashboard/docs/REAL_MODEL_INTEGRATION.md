# Original model, temporal split and rate-selection audit

## 1. Restore the colleague's workflow

The active API uses the original fitted models directly from `models_artifacts/`, their original metrics, forecast CSV, segment policies and root `submission.csv`. The original notebooks `03_modeling_and_uplift.ipynb` and `05_optimization.ipynb` were restored byte for byte. The alternative customer-level split, its training scripts and its generated model bundle have been removed from the active repository workflow; the retired experiment is retained outside the repository in `/private/tmp/eliza-retired-customer-split-20261128`.

No original source dataset, fitted model binary, optimization export or supplied submission was overwritten.

## 2. Locate and verify his exact split

Source: first code cell of `notebooks/03_modeling_and_uplift.ipynb`:

```python
df_train = train_data[train_data["data_split"] == "train"].copy()
df_val = train_data[train_data["data_split"] == "validation"].copy()
df_test = train_data[train_data["data_split"] == "test"].copy()
```

These filters were verified directly against `prepared_data/training_data.csv`:

| Split | Rows | Month indices | Calendar | Role |
| --- | ---: | --- | --- | --- |
| train | 168,850 | 13–17 | January–May 2025 | Fitting trees |
| validation | 67,540 | 18–19 | June–July 2025 | Early stopping |
| test | 67,540 | 20–21 | August–September 2025 | Final evaluation only |

The observation keys `(user_id, month_index, category_id)` are disjoint across these periods. Each period represents 1,535 source customer identities. Test observations are not used in fitting or early stopping; this is a valid temporal holdout. Repeated customer identities do not invalidate it and must not be confused with an identity holdout.

The classifier fits `clf_train_pool` with `clf_val_pool` as the early-stopping evaluation set. The positive-spending regressor fits positive-target training rows and uses positive-target validation rows for early stopping. `test_pool` is predicted only after fitting for the final metrics. Original hurdle test MAE is RUB 914.14 and RMSE RUB 2,340.32.

## 3. Connect that split and model to the API

`LocalCatBoostPredictor` verifies the original model feature order, categorical inputs, source fingerprints and preparation periods. The original model version is `catboost-hurdle-e88b2b13c7885ece`; its classifier has 1,099 trees and positive-spending regressor 697 trees. Prediction is `P(purchase) × max(conditional-positive spending, 0)`.

`GET /api/v1/model` exposes typed `data_splits` with row counts, dates and whether each split is used for fitting or model selection. `GET /api/v1/customers?split=test` returns customers represented in the colleague's actual `df_test`. The dashboard defaults to that temporal test cohort and labels it accordingly.

The original October–December 2025 forecasts remain separate from the August–September evaluation period. The API uses canonical prepared inference rows to score future category/rate policies. It does not relabel historical test targets as future forecasts.

## 4. Trace the 2% recommendations

No fixed 2% rule exists. The model predicts spending for all allowed candidate rates, and the optimizer selects offers using the colleague's objective:

```text
conditional profit proxy + 0.005 × forecast spending growth
```

Higher rates increase cashback expense as well as predicted spending. For source customer 0, beauty-category objective values from the original export are 31.45 at 2%, 21.94 at 3%, and −34.55 at 5%; therefore 2% wins that comparison. The original saved segment policy itself has 10 offers at 1% and 8 at 2%. The original model's individual customer-0 preview selects 2%, 2%, and 1%.

The Pydantic prediction response now exposes `rate_options` for every allowed category/rate, including model spending, spending difference, nominal cost, expected payout, conditional profit, optimizer score and recommendation flag. The dashboard's rate comparison shows 1%, 2%, 3%, 5% and any other category-permitted rates explicitly. Rates are not randomized or forced upward to create artificial variety.

## 5. Preserve real data and existing dashboard behavior

The source repository verifies 1,535 customers, six fitted segments, 24 categories (22 eligible), 2,959,621 transactions, 594,045 inference candidates and 164,245 positive-rate quarter policies. Customer history contains actual source monthly/category observations. Mock customers, fabricated history/response formulas and old Qini/demo CSVs remain removed.

The default portfolio reproduces the original 18 segment policies and 4,605 customer offers: nominal cost RUB 97,478.71; forecast spending difference RUB 5,826,834.38; expected payout RUB 189,974.39; conditional profit RUB 62,128.55. Reduced budgets use the colleague's MILP objective and constraints. Monthly forecasts are recomputed from actual model inputs and reconciled to quarter exports.

RU/EN, themes, presentation mode, table fixes and native fragment customer selection remain in place. No retraining is needed to launch with the supplied original artifacts. Clone/reproduction instructions are in the root README.

## 6. Verification

Checks cover the actual temporal split, original model/export parity, all allowed rate options, optimizer constraints, HTTP/Pydantic validation and UI interaction. Final verification: **49 tests passed in 60.816 seconds**. Live API reports the original model `catboost-hurdle-e88b2b13c7885ece` and the original 168,850 / 67,540 / 67,540 split. Customer 0 returns rates 2%, 2%, 1%, while its digital-category candidates retain 0%, 1%, 2%, 3%, 5%, 7%, 10%. `git diff --check` passed.

Forecast differences are conditional model contrasts rather than demonstrated causal effects. Partner funding and realized October–December outcomes are unavailable; financial values remain conditional proxies.
