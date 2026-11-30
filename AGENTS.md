# AGENTS.md — CashPilot

## Mission
Build a credible finance portfolio application for corporate treasury, cash-flow forecasting and financial automation. Read `PROJECT_SPEC.md` before planning or changing code. Treat it as the product specification.

## Execution
- Work autonomously through the milestones in the specification; do not wait for approval at every step. Stop only for material blockers, irreversible actions, or scope changes requiring owner input.
- Inspect the existing repository before changing it. Preserve owner changes. Maintain `README.md`, `docs/DECISIONS.md`, `docs/DATASET.md` and `docs/ROADMAP.md` as work progresses.
- Prefer a simple, modular, reproducible Python application. Separate financial logic, data ingestion, forecasting, automation and UI. Use type hints, clear names, configuration and concise documentation. Keep notebooks exploratory, not production dependencies.
- Use a local virtual environment and pinned dependencies. Provide exact setup and run commands. Prefer free, local tools; do not introduce paid services.

## Data and financial integrity
- Use verified real public data, never synthetic business datasets. Small artificial unit-test fixtures are permitted only in tests and must be labeled as such.
- Verify provenance, license, schema, dates, currency, granularity and transaction semantics. Never redistribute restricted data; provide lawful acquisition instructions instead.
- Never treat revenue as collected cash or negative sales as supplier payments without evidence. Do not invent opening balances, due dates, financial KPIs, model scores or business impact.
- Explicitly label assumptions, hypothetical scenarios, unavailable metrics and forecast uncertainty. Preserve native currency.
- Use chronological splits and rolling-origin backtests; fit transformations only on training data. Prevent leakage and compare against simple baselines.
- Never initiate payments or send real financial instructions. Alerts and recommendations are advisory.

## Quality and security
- Validate schema, missing values, dates, signs, duplicates and reconciliation totals. Quarantine invalid records with reasons; do not silently fill financial values with zero.
- Test financial identities, forecast alignment, leakage controls, repeatable ingestion, alerts and error handling. Run `python -m pytest` and configured lint checks before committing. Add a smoke test for the UI and workflow.
- Never commit tokens, credentials, private data, virtual environments or restricted/large raw files. Use `.gitignore` and `.env.example` if needed. Do not bypass sandbox or network permissions.
- Report actual test output and limitations; never claim a test or deployment succeeded without verification.

## Git workflow
- Check `git status`, current branch and remote before changes. Fetch and integrate upstream changes safely (fast-forward only when appropriate); stop on conflicts rather than overwriting work.
- Owner authorizes ordinary pull, commit and push within this repository, subject to runtime permissions. Commit logical, tested milestones with descriptive messages; push to the current authorized branch and verify success. Respect branch protection.
- Never force-push, reset destructively, rewrite history, delete branches, change remotes or expose secrets without explicit approval. Do not stage unrelated owner changes. If push fails, report the exact blocker.

## Completion protocol
For each milestone update the roadmap and decision log, record evidence, commit and push, then continue to the next unblocked milestone. At the end provide setup commands, completed features, dataset provenance, model results, tests, commit references and remaining limitations. Keep the owner informed concisely.
