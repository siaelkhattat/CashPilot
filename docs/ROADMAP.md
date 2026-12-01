# Roadmap

Status date: 2026-12-01.

| Milestone | Status | Evidence / next gate |
|---|---|---|
| M1 — Dataset, scaffold, validation | Complete | 10,122 real rows inspected; 0 rejected; manifest/SHA-256 recorded; validation and provenance tested. |
| M2 — Ingestion, storage, treasury, EDA | Complete | 1,155 daily/241 weekly facts; repeat import idempotent; 0 continuity breaks; identities tested; EDA JSON/SVG generated. |
| M3 — Forecasting and backtests | Complete | 4 rolling 13-week folds + untouched 13-week test; seasonal-naive selected; metrics/horizon, metadata, intervals and plot saved. |
| M4 — Dashboard, scenarios, alerts | Complete | Six-tab artifact-driven UI; tested scenario identities/delays/financing; advisory alerts; AppTest + live health check pass. |
| M5 — Automation, reports, CI | Complete | Real-data workflow succeeds; SQLite run log, scheduler, Excel/PDF, error-path test and CI workflow implemented; PDF visually verified. |
| M6 — Advanced analytics and portfolio finish | Complete | Leakage-safe robust anomaly review; measured five-run workflow benchmark; architecture, actual-app screenshots, limitations and interview guide documented. |

## Acceptance discipline

Each completed milestone must have passing tests/lint, documented evidence, a logical
commit, and a verified push. Model scores and workflow timings are recorded only after
execution; no target results are predeclared.

