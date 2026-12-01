# CashPilot

CashPilot is a local-first analytical prototype for treasury monitoring, cash-flow
forecasting, scenario analysis, and workflow automation. It is a portfolio project,
not a banking system, and it never initiates payments.

## Current status

Milestones M1–M6 are complete. The selected source is the U.S. Treasury Bureau of the
Fiscal Service **Daily Treasury Statement (DTS)**. It contains observed daily opening
and closing Treasury General Account balances and daily deposits and withdrawals.
Amounts are USD millions. This is real public-sector treasury data, not a corporate
ledger; CashPilot does not present it as a private company's cash position.

See [the dataset record](docs/DATASET.md), [decisions](docs/DECISIONS.md), and
[roadmap](docs/ROADMAP.md) for evidence and limitations.

The 2026-11-30 inspection acquired 10,122 rows (2015-01-02 through 2026-11-25).
All rows passed schema validation. The internally consistent TGA regime contains
1,155 reporting days from 2022-04-18 onward; daily balance reconciliation differs by
at most USD 1 million because the publisher rounds every figure to USD millions.

![CashPilot executive dashboard](docs/assets/cashpilot-dashboard.jpg)

## Architecture

```mermaid
flowchart LR
    API[Official Fiscal Data API] --> RAW[Immutable CSV + SHA-256 manifest]
    RAW --> VAL[Schema and financial validation]
    VAL -->|invalid| Q[Quarantine with reasons]
    VAL -->|valid| NORM[Normalize and reconcile TGA facts]
    NORM --> DB[(SQLite facts and run log)]
    DB --> WEEK[Weekly treasury aggregation]
    WEEK --> FC[Rolling-origin forecast and uncertainty]
    WEEK --> AN[Backward-looking anomaly review]
    FC --> SC[Scenarios, reserve gaps and alerts]
    AN --> UI[Streamlit analyst dashboard]
    SC --> UI
    SC --> REP[Excel and PDF reports]
    REP --> SCH[Auditable local scheduled workflow]
```

## Setup

Python 3.10–3.13 and `uv` are supported.

```bash
uv sync --extra dev
```

## Acquire and validate the real dataset

```bash
uv run cashpilot-acquire --start-date 2015-01-01
uv run cashpilot-validate data/raw/<downloaded-file>.csv \
  --quarantine data/quarantine/rejected_rows.csv
uv run cashpilot-import data/raw/<downloaded-file>.csv
uv run cashpilot-forecast
uv run cashpilot-anomalies
uv run cashpilot-run \
  --source data/raw/<downloaded-file>.csv \
  --minimum-reserve 500000
uv run streamlit run app/streamlit_app.py
```

The acquisition command queries the official, unauthenticated Fiscal Data API,
preserves the unmodified API rows in a timestamped CSV, and records a SHA-256 hash
and request metadata beside it. Raw and rejected data are intentionally ignored by
Git; acquisition is reproducible and the source permits reuse without restriction.

The import command validates source rows, normalizes the four complete TGA metrics,
persists an idempotent SQLite import, writes daily and Friday-ending weekly extracts,
and produces `reports/generated/eda_summary.json` and `history.svg`. Repeating the
same source file does not create a second import.

## Quality checks

```bash
uv run python -m pytest
uv run ruff check .
```

## Financial interpretation

- The source reports USD millions, rounded to the nearest million.
- Deposits and withdrawals are cash movements. They are not revenue and expenses.
- Historical balances are used only where the source reports them.
- Missing source values are not filled with zero.
- Forecasts, scenarios, and alerts are analytical and advisory.

## Implemented modules

- immutable API acquisition and provenance manifests;
- schema/date/numeric/duplicate validation and explicit quarantine output;
- daily TGA normalization with a ±USD 1 million source-rounding tolerance;
- SQLite import ledger and daily fact table with SHA-256 idempotency;
- weekly treasury aggregation, flow identities, balance reconciliation and continuity
  checks;
- reproducible descriptive diagnostics and observed-history SVG.
- rolling-origin 13-week backtests across naive, annual seasonal-naive, additive ETS
  and SARIMA candidates, with an untouched final test and residual-simulation
  uncertainty artifacts.
- six-tab Streamlit dashboard with data-quality evidence, history, model evaluation,
  explicit scenario controls and advisory reserve/funding/freshness alerts.
- backward-looking robust anomaly scores for analyst review, explicitly never fraud
  labels, plus tested prevention of future-data leakage.
- durable workflow logging, local weekly scheduling, Excel/PDF analyst reports and
  GitHub Actions CI.

## Verified forecasting result

Four rolling validation origins selected the 52-week seasonal-naive model independently
for deposits and withdrawals. On the untouched final 13 weeks it achieved 13.12% WAPE
for deposits and 16.72% for withdrawals, versus 17.88% and 20.31% for the plain naive
baseline. The nominal 90% intervals under-covered (76.9% and 69.2%), so the UI and
reports must present them as limited-sample uncertainty, not calibrated guarantees.

Generated local artifacts include validation/test predictions, metrics by horizon,
model metadata, the next 13-week conditional forecast, and an uncertainty chart under
`reports/generated/`.

The dashboard reads generated artifacts rather than hard-coded demo values. Scenario
reserve thresholds, timing delays, flow stresses and financing are explicit user inputs;
scenario paths are always labeled modeled and never overwrite observations.

The anomaly review compares each weekly inflow, outflow and net flow with only its
preceding 26 weeks using a median/MAD robust score. On this acquisition it scores 645
target-weeks and flags two net-flow observations at the configured absolute score of
4.0. Both occur in April and may be calendar effects; without event or fraud labels,
they are review prompts only. Payment-delay prediction is intentionally omitted because
the source has no invoice due dates or settlement dates. See
[advanced analytics](docs/ADVANCED_ANALYTICS.md).

![CashPilot forecast and model evidence](docs/assets/cashpilot-models.jpg)

## Local automation and reports

`cashpilot-run` performs validation, idempotent import, aggregation, forecasting, KPI
calculation, alert evaluation, Excel/PDF report generation, and durable SQLite run
logging. It fails closed and records the exact stage and error if a step fails.

Reports are written to:

- `output/excel/cashpilot_treasury_report.xlsx`
- `output/pdf/cashpilot_treasury_report.pdf`

To run a local weekly process every Monday at 07:00 Casablanca time:

```bash
uv run cashpilot-schedule \
  --source data/raw/<downloaded-file>.csv \
  --day-of-week mon --hour 7 --minute 0 \
  --timezone Africa/Casablanca
```

The scheduler is a foreground local process and stops safely with `Ctrl-C`. It sends no
email and requires no credentials or paid API. See [automation details](docs/AUTOMATION.md).

## Measured evidence and portfolio narrative

The selected model improves untouched-test WAPE by 4.76 percentage points for deposits
and 3.59 points for withdrawals versus plain naive, while its uncertainty intervals
remain visibly under-calibrated. A five-run local benchmark compares the integrated
single-process workflow with the same automated stages launched as four processes; it
measures orchestration overhead only, not analyst labor or monetary savings. Exact
samples and limitations are in [measured impact](docs/IMPACT.md). For an interview-ready
problem, design, tradeoff and usage explanation, see [the portfolio guide](docs/PORTFOLIO.md).

## Known limitations

- Sovereign TGA activity has different drivers from a corporate operating ledger.
- The coherent four-field reporting regime begins in April 2022, leaving 241 weeks.
- Forecasts are univariate and calendar seasonality is learned from a small sample.
- Nominal 90% intervals covered only 76.9% of deposit and 69.2% of withdrawal test
  observations; they are uncertainty guides, not guarantees.
- Scenarios are conditional assumptions. The USD 500,000 million example reserve is
  hypothetical and is not a Treasury policy threshold.
- There are no invoices, counterparties, due dates, settlement dates or fraud labels,
  so DSO/DPO/DIO/CCC and payment-delay or fraud performance metrics are unavailable.

