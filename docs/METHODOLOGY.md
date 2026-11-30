# Financial and time-series methodology

## Units, signs, and identities

CashPilot preserves the Daily Treasury Statement's native **USD millions**. Normalized
`inflows` and `outflows` are nonnegative magnitudes. A publisher reversal that makes a
daily total negative is quarantined for review rather than silently re-signed.

For reporting date or aggregation period *t*:

```text
net_cash_flow[t] = inflows[t] - outflows[t]
expected_closing[t] = opening_cash[t] + net_cash_flow[t]
```

The observed source close remains authoritative. `reconciliation_difference` is
`observed closing - expected closing`. Daily differences within ±USD 1 million are
accepted solely because every source component is independently rounded to millions.
Larger differences fail normalization. Each observed opening is also checked against
the previous observed close.

## Import and validation

1. Raw API rows and a provenance manifest are timestamped and never overwritten.
2. Required fields, ISO dates, numeric strings and the (`record_date`, `account_type`)
   key are validated.
3. The post-2022 TGA metrics are pivoted only when a date has exactly one opening,
   deposits, withdrawals and closing row.
4. Invalid/incomplete/unreconciled dates are written with reasons to quarantine.
5. A SHA-256 import key makes repeated imports idempotent. SQLite writes occur in one
   transaction and retain the import lineage.

No missing monetary amount is filled with zero.

## Weekly aggregation

Friday-ending weeks are the operational modeling frequency. Deposits, withdrawals and
net flow are sums of available reporting days; opening and closing cash are the first
and last observed balances. `reporting_days` is retained. No calendar row is created
for a weekend, federal holiday or missing report.

The 2026-11-30 run contains 241 weeks: 192 with five reports, 48 with four and one
partial boundary week with three. Weekly balance reconciliation can accumulate daily
rounding and had a maximum absolute difference of USD 3 million.

## M2 observed evidence

From 2022-04-18 through 2026-11-25:

- 1,155 daily facts and zero continuity breaks;
- total deposits USD 153,922,894 million;
- total withdrawals USD 153,577,804 million;
- total net flow USD 345,090 million;
- opening balance USD 578,473 million and final observed close USD 923,563 million;
- 775 dates reconcile exactly and all 1,155 fall within ±USD 1 million.

These very large values are U.S. sovereign treasury operations. They are not corporate
revenue, supplier payments, profit or business impact.

## Exploratory diagnostics

The generated EDA artifact reports ranges, quartiles, standard deviations, IQR review
flags and autocorrelation at 1, 4, 13, 26 and 52 weekly lags. The observed weekly
inflow/outflow series show material seasonal autocorrelation (for example lag-13
correlations near 0.78–0.80), while net flow is much less persistent at lag 1. IQR
flags are unusual magnitudes only, never fraud labels.

There are 48 absent Monday–Friday dates in the normalized range, including federal
holidays. They are reported descriptively and not treated as errors or zero activity.
Formal stationarity tests, model transformations and leakage-safe model selection are
deferred to M3, where they are fit/evaluated within chronological training windows.

## Unsupported metrics

DSO, DPO, DIO, cash conversion cycle and working capital remain unavailable: the
source has no invoices, receivables, payables, inventory, credit sales/purchases or
balance sheet. Cash runway is not reported because sovereign TGA flows do not support
a meaningful corporate burn interpretation.
