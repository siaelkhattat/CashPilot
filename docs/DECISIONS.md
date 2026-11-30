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

