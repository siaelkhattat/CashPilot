# Forecasting evaluation

Run date: 2026-11-30. Currency and unit: USD millions. Source: U.S. Treasury Daily
Treasury Statement. These results describe sovereign cash operations, not a corporate
treasury or promised future performance.

## Chronological design

- Modeling frequency: 241 Friday-ending weeks from the coherent post-2022 regime.
- Targets: deposits (`inflows`) and withdrawals (`outflows`) separately. Net flow is
  derived as inflows minus outflows; it is not optimized with a percentage metric near
  zero.
- Forecast horizon: 13 weeks.
- Rolling validation: four origins ending 2025-08-29, 2025-11-28, 2026-02-27 and
  2026-05-29; 52 predictions per target and model.
- Final test: the last 13 weeks, held untouched until one model per target was selected.
- All scaling, state estimation and seasonal initialization occur inside each training
  fold. No future observation or exogenous input is used.

Candidates were plain last-value naive, 52-week seasonal naive, additive damped-trend
Holt-Winters with 52-week seasonality, and SARIMA (1,0,1)×(1,0,0)[13]. The seasonal
periods reflect measured lag-52 and lag-13 correlation. XGBoost was not added: only 241
weekly observations exist and classical candidates already establish a strong,
interpretable benchmark.

## Rolling-validation result

| Target | Model | WAPE | MAE | RMSE | Signed bias |
|---|---:|---:|---:|---:|---:|
| Deposits | Seasonal naive 52 | **11.28%** | 86,075 | 103,819 | -64,154 |
| Deposits | SARIMA | 11.37% | 86,754 | 117,164 | -30,231 |
| Deposits | ETS | 12.60% | 96,138 | 116,839 | -21,068 |
| Deposits | Naive | 14.79% | 112,848 | 146,772 | -72,274 |
| Withdrawals | Seasonal naive 52 | **11.17%** | 84,313 | 114,111 | -53,185 |
| Withdrawals | SARIMA | 12.26% | 92,509 | 125,103 | -27,396 |
| Withdrawals | ETS | 12.58% | 94,966 | 129,401 | -31,495 |
| Withdrawals | Naive | 16.16% | 122,013 | 156,917 | -69,661 |

Bias is mean forecast minus actual. Negative values mean under-forecasting. Seasonal
naive improves validation WAPE over naive by 23.7% for deposits and 30.9% for
withdrawals. It is retained because it wins on the predeclared WAPE selection metric;
the close deposit result versus SARIMA is not described as a decisive statistical win.

## Untouched test result

| Target | Model | WAPE | MAE | RMSE | Signed bias |
|---|---:|---:|---:|---:|---:|
| Deposits | Seasonal naive 52 | **13.12%** | 103,288 | 141,539 | -28,259 |
| Deposits | Naive | 17.88% | 140,789 | 172,339 | -71,678 |
| Withdrawals | Seasonal naive 52 | **16.72%** | 132,275 | 170,460 | -62,765 |
| Withdrawals | Naive | 20.31% | 160,674 | 210,552 | -113,479 |

Relative test WAPE reductions are 26.6% and 17.7%. The test has only 13 observations
per target, so these are descriptive results with high sampling uncertainty, not
general business-impact claims.

## Stationarity and transformations

Augmented Dickey-Fuller diagnostics use only the 228 weeks before the final test.
At 5%, the test does not reject a unit root for deposit levels (p=0.546) or withdrawal
levels (p=0.629), while it rejects for net flow (p=0.0069). This supports using explicit
seasonal comparisons and cautious level forecasts. The SARIMA candidate standardizes
with mean and scale fitted separately inside every training fold; the selected seasonal
naive requires no fitted transformation.

## Uncertainty

CashPilot samples 5,000 paths from 52 paired selected-model validation residuals. Pairing
retains same-week deposit/withdrawal dependence; each path derives net flow and adds it
to the last **observed** closing balance. The resulting projected cash is conditional,
not a historical observation or a guaranteed balance.

The nominal 90% marginal intervals covered only 10/13 deposit observations (76.9%) and
9/13 withdrawal observations (69.2%) on the untouched test. This under-coverage is
prominent in metadata and downstream displays. Residual sampling also assumes
week-to-week independence and has limited regime coverage; more history or a dedicated
calibration method is required before operational reliance.

## Reproducible artifacts

`cashpilot-forecast` writes:

- `validation_predictions.csv` — every fold, target, model and horizon;
- `test_predictions.csv` — retained models and baselines on the untouched period;
- `model_metrics.csv` — MAE, RMSE, WAPE and bias overall and by horizon;
- `model_metadata.json` — configuration, cutoffs, package versions, ADF results,
  selected models and interval limitations;
- `forecast.csv` — 13 conditional future weeks with point and interval paths;
- `forecast.svg` — actual history and conditional projected cash visualization.
