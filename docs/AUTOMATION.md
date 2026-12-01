# Automation, reporting and run operations

## End-to-end command

```bash
uv run cashpilot-run \
  --source data/raw/dts_operating_cash_balance_<timestamp>.csv \
  --database data/cashpilot.sqlite \
  --artifacts-dir reports/generated \
  --output-root output \
  --minimum-reserve 500000
```

The reserve above is an explicit hypothetical threshold in USD millions, not a source
observation or policy recommendation.

Stages execute in this order:

1. validate source schema, dates, monetary fields and duplicate keys;
2. normalize/reconcile daily TGA facts and perform idempotent SQLite import;
3. aggregate weekly facts and refresh descriptive diagnostics;
4. run rolling-origin model comparison, untouched test and 13-week forecast;
5. score backward-looking robust anomaly flags for analyst review;
6. calculate only supported treasury KPIs;
7. evaluate local advisory alerts;
8. generate Excel and PDF analyst reports;
9. finalize the SQLite run record and JSON workflow summary.

Each `workflow_runs` record stores a UUID, UTC timestamps, status, current/final stage,
source path, elapsed seconds, bounded error details and result JSON. On invalid input the
workflow stops at importing, records `failed`, produces no forecast/report, and leaves
the prior successful forecast distinguishable as stale.

## Scheduled operation

```bash
uv run cashpilot-schedule \
  --source data/raw/dts_operating_cash_balance_<timestamp>.csv \
  --day-of-week mon --hour 7 --minute 0 \
  --timezone Africa/Casablanca
```

APScheduler runs one job at a time, coalesces missed executions, allows a one-hour
misfire grace period and keeps the process local. `--run-now` performs one refresh before
starting the schedule. `Ctrl-C` stops safely. The source path is explicit; acquiring a
new official file remains a deliberate separate action so revisions and hashes are
visible.

## Reports

The Excel workbook contains executive summary, forecast, model metrics, advisory alerts,
weekly cash, daily cash and unavailable-KPI sheets. Headers, filters, frozen panes and
column widths are generated consistently.

The PDF contains observed/conditional cash summary, a 13-week uncertainty chart, full
forecast table, validation/test model evidence, advisory alerts, provenance and
limitations. It is generated with ReportLab, reopened with pypdf for structural/text
checks, rendered to PNG with Poppler, and visually inspected before milestone delivery.

Stable local outputs:

- `output/excel/cashpilot_treasury_report.xlsx`
- `output/pdf/cashpilot_treasury_report.pdf`

Generated files are ignored by Git and reproducible from the lawful public source.

## Verified run evidence

The final M5 real-data run on 2026-11-30:

- used the 10,122-row source acquisition and reused import ID 1 idempotently;
- processed 1,155 daily and 241 weekly facts with zero rejected normalized rows;
- selected annual seasonal-naive for both cash-flow targets;
- produced one alert: measured forecast-interval under-coverage;
- generated the Excel workbook and a three-page A4 PDF;
- completed successfully in approximately 3.5 seconds on this machine.

That timing is a single execution observation, not a productivity-savings claim. The
M6 benchmark uses equivalent automated stages and is documented in
[`IMPACT.md`](IMPACT.md); it is deliberately not described as a manual-process saving.

## Continuous integration

`.github/workflows/ci.yml` uses pinned lockfile dependencies on Python 3.12, then runs
Ruff lint, Ruff format check and the complete artificial-fixture test suite. CI never
downloads the production dataset and never needs secrets.
