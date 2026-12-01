# Advanced analytics

## Scope decision

The stable MVP supports one justified advanced feature: weekly transaction-magnitude
review. Payment-delay prediction was not implemented because the Daily Treasury
Statement contains no invoice, due-date, settlement-date, counterparty or censored
receivable records. Creating those fields would violate the real-data requirement.

## Backward-looking robust anomaly review

For deposits, withdrawals and net cash flow separately, CashPilot compares each week
with the preceding 26 observations. The center is the prior rolling median and the scale
is the prior rolling median absolute deviation (MAD):

```text
robust z = 0.6745 * (current value - prior median) / prior MAD
```

The current observation is excluded with a one-period shift, at least 13 prior weeks
are required, and no score is emitted when prior MAD is zero. An absolute robust score
of 4.0 is the review threshold. Tests mutate future observations and confirm that past
scores do not change.

## Observed result

On the 241-week coherent TGA history, 645 target-weeks had sufficient nonzero-MAD
history. Two observations were flagged, both for net cash flow:

| Week ending | Observed net flow (USDm) | Prior median (USDm) | Prior MAD (USDm) | Robust score |
|---|---:|---:|---:|---:|
| 2025-04-18 | 281,876 | -9,322.0 | 42,460 | 4.626 |
| 2026-04-17 | 295,418 | -6,052.5 | 41,676 | 4.879 |

The recurring April timing suggests a plausible calendar or tax-receipt effect, but the
dataset does not identify causes. These are **unusual magnitudes for analyst review**,
not fraud labels. There is no labeled ground truth, so precision, recall, PR-AUC and
fraud-detection claims would be invalid.

![CashPilot history and anomaly-review screen](assets/cashpilot-anomalies.jpg)

## Why not Isolation Forest

The transparent rolling statistic matches the operational question, exposes its prior
comparison window and works with only 241 weekly observations. An unsupervised forest
would add tuning and explanation burden without labeled evidence that its rankings are
more useful. The robust method is intentionally simple, auditable and leakage-safe.
