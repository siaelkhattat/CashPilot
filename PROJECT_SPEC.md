# CashPilot — Predictive Treasury & Cash Flow Automation

## 1. Vision
Create an end-to-end portfolio project demonstrating corporate finance, treasury management, econometrics, machine learning, data engineering and workflow automation. The intended user is a treasury analyst monitoring cash movements, forecasting liquidity and evaluating financial decisions. The project is an analytical prototype, not a production banking system.

## 2. Dataset gate (first priority)
Research at least three publicly available real financial datasets. Verify original source, direct access link, license, whether observations are real, schema, period, frequency, currency, coverage and missingness. Prefer corporate bank/ledger transactions with dates, amounts and cash direction; ideally also balances, invoice due dates and actual settlements. Prefer multiple years of daily or weekly observations, sufficient for 13-week backtesting.

Download and inspect the strongest lawful candidate; document evidence and alternatives in `docs/DATASET.md`. Select the best candidate autonomously if it supports credible cash-flow forecasting. Do not join unrelated entities as one company. Do not generate synthetic production data. If only sales or invoice data is available, label the target accurately (e.g. sales or expected receipts, not realized cash flow); if no suitable cash-flow dataset is accessible, stop the affected implementation and report options. Build independent infrastructure only if useful. Do not claim true liquidity forecasts without cash balance data. An explicitly user-entered opening balance may support a clearly labeled conditional scenario, not a historical observation.

## 3. Core MVP
1. **Data pipeline:** reproducible import of approved CSV/Excel data, schema validation, normalized cash transactions, deduplication with documented keys, rejected-row report and SQLite persistence. Preserve immutable raw data and provenance. Make repeated imports idempotent. Use only evidence-supported categories and cash direction.
2. **Treasury analytics:** summarize daily/weekly cash inflows, outflows and net flows. Reconcile totals to source; distinguish internal transfers if identifiable. Calculate opening/closing balances only when supported or explicitly supplied for a scenario.
3. **Time series analysis:** plot historical series; inspect gaps, outliers, trend, seasonality, autocorrelation and stationarity as appropriate. Document frequency choice and whether missing periods actually mean zero activity. Forecast inflows and outflows separately where possible, derive net flow and cumulative cash position. Compare direct net forecasting if useful.
4. **Forecasting:** target rolling 13-week horizon with shorter horizons if data support requires it. Compare naive and seasonal-naive baselines where appropriate, ETS/Holt-Winters, and ARIMA/SARIMA; optionally compare lag-feature XGBoost if enough history exists. Use models justified by data, not every model mechanically. Retain the best validated method; do not assume ML improves accuracy.
5. **Scenario simulator:** base, optimistic and pessimistic assumptions; stress collections, delay receipts where timing permits, increase outflows and model explicit financing inflows/outflows. Show weekly cash path, minimum cash, first reserve breach and funding gap. Distinguish modeled scenarios from actual observations and avoid counting invoice payments twice.
6. **Dashboard:** professional Streamlit UI with data quality, executive treasury overview, historical analysis, forecast with uncertainty, scenario controls, alerts and model evaluation. Clearly show dataset, period, currency, last run, forecast origin and limitations. No hard-coded demo results.
7. **Automation:** CLI workflow for import, validation, aggregation, forecast refresh, KPI calculation, alert evaluation, report generation and run logging. Support local scheduled operation using a documented scheduler (e.g. APScheduler) and manual execution. Generate local alerts and Excel/PDF reports. Do not require real email credentials or paid APIs. Fail safely on invalid data and distinguish stale forecasts from fresh ones.

## 4. Financial methodology
For period t, using nonnegative inflow and outflow magnitudes:
- Net cash flow = inflows - outflows.
- Closing cash = opening cash + net cash flow.
- Next period opening cash = previous closing cash.
- Reserve gap = max(0, configured minimum reserve - closing cash).
- Funding gap to zero = max(0, -closing cash).
- DSO = average accounts receivable / credit sales × days in period.
- DPO = average accounts payable / credit purchases × days in period (COGS proxy only if justified and labeled).
- DIO = average inventory / COGS × days in period.
- Cash conversion cycle = DSO + DIO - DPO.
- Working capital = current assets - current liabilities.
- Cash runway = available cash / positive average net cash burn per period, where meaningful.

Only calculate balance-sheet and invoice-based KPIs when necessary fields exist; otherwise mark unavailable with reasons. Handle zero denominators. Define signs, accounting periods, aggregation, currency and assumptions in documentation. Never confuse cash and accruals.

## 5. Forecast evaluation
- Define an as-of date; use data available at that date only. Sort chronologically. Reserve a final untouched test period; tune on earlier rolling-origin validation windows. Use a horizon matching the operational forecast where feasible.
- Fit preprocessing inside each training fold; lag and rolling features must be backward-looking. Exogenous inputs must be known at forecast time or explicitly modeled scenarios.
- Report MAE, RMSE, WAPE (undefined for zero absolute actual sum), and signed forecast bias, with results by horizon and target. Avoid percentage errors unsuitable for near-zero net cash flows. Compare all models on identical folds and dates.
- Estimate uncertainty using suitable model intervals or backtest residuals; report empirical coverage when possible. Propagate joint flow uncertainty into cumulative balances where feasible; do not simply add marginal interval endpoints as if they formed calibrated cash intervals.
- Save reproducible evaluation tables, plots, configuration, training cutoff and model metadata. Document limitations of small samples and regime change. If history is inadequate, report that honestly and reduce horizon or scope.

## 6. Conditional advanced ML features
Implement only when the selected dataset supports them and the MVP is stable:
- Payment delay prediction: target actual settlement date minus due date, or probability of late payment. Use only features available at prediction time; handle unpaid/censored invoices appropriately and validate chronologically. Compare simple baselines with regression or classification models. Show MAE in days or PR-AUC, precision, recall and calibration as applicable.
- Transaction anomaly detection: use residuals, robust rolling statistics or Isolation Forest when appropriate. Flag unusual observations for review; do not label them fraud without ground truth.
- Invoice-level expected receipts may complement aggregate forecasts, but prevent double counting.

## 7. Proposed stack and structure
Prefer Python, pandas, NumPy, SQLite, statsmodels, scikit-learn, Streamlit, Plotly, pytest, openpyxl and ReportLab. XGBoost and scheduling dependencies are optional and justified by need. Use GitHub Actions for lightweight CI if available. Start local-first, no paid API or LLM dependency. Adapt to the available environment and record decisions.

```text
CashPilot/
  AGENTS.md
  PROJECT_SPEC.md
  README.md
  pyproject.toml
  .gitignore
  app/                 # Streamlit pages
  src/cashpilot/       # ingestion, validation, treasury, forecasting,
                       # scenarios, reporting, automation
  scripts/             # acquisition and workflow CLI
  data/                # ignored raw/processed data; acquisition guide
  notebooks/           # optional exploratory analysis
  tests/
  reports/             # reproducible outputs; ignore restricted contents
  docs/                # dataset, decisions, roadmap, methodology
  .github/workflows/   # CI when feasible
```

## 8. Milestones (execute sequentially)
- M1 — Inspect repo, verify and acquire data, document selection, scaffold package and environment, add validator and basic tests. Acceptance: real dataset inspected, reproducible acquisition instructions, documented schema and license, test results.
- M2 — Build ingestion, storage, treasury calculations and exploratory time series analysis. Acceptance: reconciled totals, repeatable imports, tested financial identities and documented missingness.
- M3 — Build forecast baselines, model comparison, chronological backtesting and forecast artifacts. Acceptance: measured metrics, leakage tests, horizon alignment, uncertainty limitations.
- M4 — Build dashboard, scenario engine and liquidity alerts. Acceptance: UI smoke test; scenario calculations tested; no unsupported cash metrics.
- M5 — Automate complete workflow, local scheduling, reports, run logs and CI. Acceptance: end-to-end run on real data, error-path tests, repeatable run commands.
- M6 — Add justified advanced ML if feasible, benchmark business impact and finish portfolio documentation. Acceptance: clear README, architecture diagram, screenshots from actual application, model/data limitations, measured evidence and interview-ready explanation.

Commit and push each completed milestone per AGENTS.md; continue without routine approval. Do not mark work complete merely because placeholders exist.

## 9. Impact and final deliverables
Demonstrate value using measured workflow execution time compared with a defined manual or baseline process, forecast accuracy vs naive methods, and retrospective reserve breach alerts where actual balances exist. Use repeatable timing tests and state the sample size; do not invent savings, avoided losses or performance improvements. Separate scenario outcomes from measured outcomes.

Deliver a runnable repository with documented installation, dataset acquisition, tests, forecast evaluation, dashboard, automation commands, report examples, decision log and known limitations. Preserve real data licensing. Explain the financial problem, why time series is needed, the model choice and evidence, and how a treasury analyst would use the results. A usable, truthful MVP is preferable to unsupported advanced features.
