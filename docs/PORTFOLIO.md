# Portfolio and interview guide

## The problem

A treasury analyst needs one reproducible view of observed cash movements, liquidity
history, a 13-week conditional outlook, reserve-risk scenarios and evidence that each
refresh succeeded. Spreadsheet handoffs can obscure provenance, stale forecasts and
financial sign errors. CashPilot packages those controls into a local, auditable
workflow without pretending to be a payment system.

## Why time series

Cash movements are ordered, seasonal and dependent on the information available at the
forecast origin. Random train/test splits would leak future reporting patterns. The
project therefore aggregates reconciled daily facts to Friday-ending weeks, holds out
the final 13 weeks, and selects models on four earlier rolling 13-week origins.

## Why the simple model won

Naive, annual seasonal-naive, additive ETS and SARIMA were evaluated on identical
dates. Annual seasonal-naive achieved the lowest validation WAPE for both deposits and
withdrawals, then beat plain naive on the untouched test. The retained model is simple
because the data selected it, not because advanced methods were unavailable.

## Analyst workflow

1. Acquire an official API extract and preserve its hash and request metadata.
2. Validate schema, dates, signs, duplicates and balance reconciliation; quarantine
   invalid rows rather than filling missing financial values with zero.
3. Run the integrated refresh and inspect its durable run status.
4. Review data quality, forecast evidence and limited-sample uncertainty in Streamlit.
5. Stress deposits, withdrawals, receipt timing and explicit financing; treat the path
   as conditional and advisory.
6. Review unusual magnitudes, alerts and the local Excel/PDF pack before any external
   treasury decision process.

## Design tradeoffs

- SQLite and local files maximize reproducibility and minimize credentials, but do not
  provide multi-user concurrency or enterprise access controls.
- Weekly aggregation fits a 13-week treasury cadence and reduces holiday irregularity,
  but hides intraday and daily liquidity risk.
- Separate flow forecasts preserve financial identities; their cumulative balance path
  still depends on the last observed close and model error.
- Paired residual simulation preserves contemporaneous inflow/outflow dependence, but
  only 52 validation residual pairs support it and future-week independence is assumed.
- The anomaly review is transparent and leakage-safe, but it has no causal or fraud
  interpretation.

## What I would build next with suitable data

With a lawful corporate ledger, I would add account/currency dimensions, internal
transfer matching, bank-statement reconciliation and known-at-origin calendar features.
With invoices and settlements, I would add censored payment-delay models and evaluate
MAE or calibrated late-payment classification chronologically. Production operation
would also require authentication, role-based access, encrypted secrets, monitoring,
backup/restore and governed approval integrations; payment initiation would remain
outside this analytical service.
