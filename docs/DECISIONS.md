# Decision log

## ADR-001 — Select the Daily Treasury Statement

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** use the U.S. Treasury Fiscal Data Daily Treasury Statement Operating
  Cash Balance table as the primary source, with deposits/withdrawals detail available
  for later categorization.
- **Rationale:** it is real, official, openly licensed, reproducibly accessible, has
  more than a decade of daily cash flows, and includes observed balances needed for
  honest liquidity reconciliation. Public-sector rather than corporate context is an
  explicit limitation.
- **Alternatives:** PKDD'99 has uncertain modern licensing and unrelated retail
  accounts; UCI Online Retail II records invoices rather than settled cash.

## ADR-002 — Preserve publisher units and structural nulls

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** store source monetary values in native USD millions and never convert
  structural nulls to zero. Normalized flow magnitudes will be nonnegative except when
  an explicitly documented publisher reversal is retained and flagged.
- **Rationale:** avoids false precision, silent imputation, and sign ambiguity.

## ADR-003 — Local-first, reproducible Python package

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** use a `src/` Python package, `uv` lockfile, timestamped immutable raw
  downloads, SQLite for normalized data, and local artifacts. No paid service or secret
  is required.
- **Rationale:** transparent portfolio execution and repeatability.

## ADR-004 — Analyze the coherent TGA reporting regime at weekly frequency

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** normalize from 2022-04-18 onward, when opening balance, deposits,
  withdrawals and closing balance are all present as explicit Table I rows. Aggregate
  flows into Friday-ending weeks without inserting missing weekdays.
- **Rationale:** this avoids an undocumented mapping across the April 2022 structure
  change. Weekly data align with the 13-week treasury horizon, retain 241 observations,
  reduce reporting-calendar irregularity, and still preserve observed first/last
  balances. A missing report or federal holiday is not assumed to be a zero-flow day.

## ADR-005 — Treat ±USD 1 million as publisher-rounding tolerance

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** accept a daily identity difference of at most one USD million and store
  the difference. Reject larger differences. Never replace the observed close with a
  calculated close.
- **Rationale:** all source fields are rounded independently to the nearest million.
  The real inspection found only -1, 0 and +1 million differences, while consecutive
  observed opening/closing balances matched exactly.

## ADR-006 — Retain annual seasonal-naive forecasts after validation

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** forecast weekly deposits and withdrawals separately with the value from
  52 weeks earlier, then derive net flow and a conditional cumulative balance path.
- **Rationale:** over four identical rolling 13-week folds, seasonal-naive produced the
  lowest WAPE for both targets. It narrowly beat SARIMA for deposits and materially beat
  it for withdrawals; additive ETS and plain naive were worse. Model simplicity is not
  a fallback here—it is the measured winner. The untouched test was not used for this
  selection.

## ADR-007 — Use paired residual simulation with an under-calibration warning

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** sample paired inflow/outflow residuals from selected-model validation
  predictions to preserve contemporaneous dependence, propagate simulated net flow
  into cumulative cash, and truncate impossible negative flow magnitudes at zero.
- **Rationale:** this is more coherent than adding marginal interval endpoints. It has
  only 52 paired residuals and assumes independence across future weeks. Nominal 90%
  marginal intervals covered 76.9% of inflow and 69.2% of outflow observations on the
  untouched test, so all outputs explicitly warn that calibration is weak.

## ADR-008 — Keep scenarios explicit and separate from observations

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** scenario controls modify forecast deposits and withdrawals only. A
  delayed share is removed from its original week and added once at the destination;
  amounts shifted past week 13 are disclosed separately. Financing inflows/outflows are
  explicit schedules. Paths begin at the last observed close and remain `is_observed =
  false`.
- **Rationale:** prevents double-counting expected receipts, preserves financial
  identities, and makes hypothetical assumptions auditable.

## ADR-009 — Advisory local alerts and artifact-driven UI

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** Streamlit reads SQLite/forecast artifacts and raises local alerts for
  stale forecasts, conditional reserve breaches, negative modeled cash and interval
  under-coverage. It never sends instructions or initiates payments.
- **Rationale:** provides a credible analyst workflow without credentials, external
  messaging or unsupported automation.

## ADR-010 — Transactional workflow with durable stage logging

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** expose one `cashpilot-run` command that records `running`, `succeeded`
  or `failed` in SQLite with the current stage, timing, result or bounded error text.
  Invalid source data stops before forecast/report refresh.
- **Rationale:** distinguishes a fresh successful forecast from stale artifacts after a
  failure and makes scheduled operation auditable.

## ADR-011 — Local scheduler and local reports only

- **Date:** 2026-11-30
- **Status:** accepted
- **Decision:** use a foreground APScheduler weekly cron trigger with one coalescing job,
  and generate local Excel/PDF files. Do not require email, cloud storage, bank access or
  paid services.
- **Rationale:** satisfies repeatable automation while preserving the advisory-only,
  local-first security boundary.

## ADR-012 — Prefer transparent robust anomaly review over unsupported ML claims

- **Date:** 2026-12-01
- **Status:** accepted
- **Decision:** score weekly deposits, withdrawals and net cash flow against only their
  prior 26 weeks using rolling median/MAD, require at least 13 prior observations and
  flag absolute robust scores of at least 4.0 for analyst review. Do not implement
  payment-delay prediction or label any observation as fraud.
- **Rationale:** the 241-week series supports an auditable unusual-magnitude screen, but
  it has no invoice due/settlement dates, counterparties or anomaly ground truth.
  Isolation Forest would add opacity and tuning without evidence of superior analyst
  value. The shifted rolling window and future-mutation test provide explicit leakage
  control.

## ADR-013 — Measure automation overhead without claiming labor savings

- **Date:** 2026-12-01
- **Status:** accepted
- **Decision:** benchmark the integrated single-process workflow against the same
  import, forecast, anomaly and reporting stages launched as four Python processes,
  using one warmup and five alternating timed repetitions per mode.
- **Rationale:** this comparison is repeatable and isolates local orchestration overhead.
  It is not a manual analyst baseline, human productivity estimate, avoided loss or
  monetary benefit, so none of those claims are made.

