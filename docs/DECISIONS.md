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

