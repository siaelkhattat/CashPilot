# Scenario engine and advisory alerts

## Purpose

Scenarios answer “what if?” questions against the selected 13-week flow forecast. They
are conditional calculations, not actual observations, promises, payment instructions
or estimates of corporate revenue and expense.

Every path starts with the last observed TGA closing balance. For week *t*:

```text
scenario net flow = adjusted deposits - adjusted withdrawals
                    + financing inflow - financing outflow
scenario closing cash = scenario opening cash + scenario net flow
reserve gap = max(0, user reserve - scenario closing cash)
funding gap to zero = max(0, -scenario closing cash)
```

The next opening is the previous scenario close. The engine reports the minimum cash,
date of minimum, first reserve breach, maximum reserve gap, and maximum funding gap.

## Assumptions

- **Base:** no change to selected-model point forecasts.
- **Optimistic preset:** deposits +5%, withdrawals -2%.
- **Pessimistic preset:** deposits -10%, withdrawals +8%, with 25% of deposits delayed
  two weeks.
- **Custom controls:** users can change deposits/withdrawals, delayed share/timing,
  reserve, week-one financing inflow, and week-13 financing repayment.

Delayed receipts are shifted, not copied. The delayed share is removed from its
original week and appears once after the chosen delay. Amounts whose destination falls
beyond week 13 are excluded from the horizon and reported as deferred beyond horizon.
This is aggregate timing stress, not invoice-level collection modeling; the source has
no due dates or settlements.

## Alerts

All alerts are local and advisory:

- `STALE_FORECAST` when the observed forecast origin is older than the configured
  freshness limit;
- `RESERVE_BREACH` when a conditional close falls below the user-entered reserve;
- `NEGATIVE_CASH` when a conditional close is below zero;
- `INTERVAL_UNDERCOVERAGE` when measured untouched-test coverage is materially below
  the nominal interval level.

No alert sends email, triggers financing, initiates a payment or communicates a real
financial instruction.

## Dashboard

The six tabs cover executive overview, data quality, history, forecast/model evidence,
scenarios/alerts and limitations. It shows the dataset, observed period, currency/unit,
last model run, forecast origin, selected models, test coverage and unsupported KPIs.
All displayed numbers come from SQLite or reproducible forecast artifacts.

Verification on 2026-11-30:

- Streamlit `AppTest` rendered all six tabs without an exception using an explicitly
  artificial isolated smoke fixture.
- A real local Streamlit server started successfully and `/_stcore/health` returned
  `ok` against the actual generated CashPilot artifacts.
- Scenario/alert tests cover identities, reserve/funding gaps, receipt shifting without
  double counting, financing schedules, invalid inputs, staleness and calibration.
