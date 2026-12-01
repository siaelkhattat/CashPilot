# Measured evidence and impact boundaries

## Forecast accuracy against baseline

The final 13 weeks were untouched during selection. Annual seasonal-naive was selected
on four earlier rolling 13-week validation origins and then compared with plain naive
on that test:

| Target | Selected test WAPE | Plain-naive test WAPE | Improvement |
|---|---:|---:|---:|
| Deposits | 13.12% | 17.88% | 4.76 percentage points (26.6% relative) |
| Withdrawals | 16.72% | 20.31% | 3.59 percentage points (17.7% relative) |

These are retrospective forecasting results on sovereign cash flows, not evidence of
profit, avoided borrowing or corporate deployment performance. Nominal 90% interval
coverage was only 76.9% for deposits and 69.2% for withdrawals, so point-forecast
improvement does not establish calibrated tail-risk estimates.

## Workflow benchmark

On 2026-12-01, `scripts/benchmark_workflow.py` used the same 10,122-row official source
and equivalent import, forecast, anomaly and report work in both modes:

- integrated mode: one `cashpilot.automation` Python process;
- modular baseline: four sequential Python processes for import, forecast, anomaly and
  reporting;
- one untimed warmup per mode;
- five timed repetitions per mode, with execution order alternated;
- subprocess output suppressed and temporary isolated databases/artifacts used.

| Mode | Timed samples (seconds) | Mean | Median | Sample SD |
|---|---|---:|---:|---:|
| Integrated | 5.959, 7.050, 5.514, 4.649, 5.703 | 5.775 | 5.703 | 0.866 |
| Four-process baseline | 6.479, 7.353, 7.615, 7.436, 9.796 | 7.736 | 7.436 | 1.232 |

The integrated median was 23.3% lower, or 1.30× as fast when expressed as baseline
median divided by integrated median. This result measures local Python process startup
and orchestration overhead on one machine. It is **not** a manual analyst comparison,
labor saving, monetary saving, service-level guarantee or production benchmark.

Reproduce it with:

```bash
uv run python scripts/benchmark_workflow.py \
  --source data/raw/<downloaded-file>.csv \
  --repetitions 5 \
  --output reports/generated/benchmark.json
```

## Retrospective reserve evidence

Actual closing balances are available, so historical threshold crossings could be
counted for an explicitly chosen threshold. CashPilot does not publish a retrospective
"breach prevention" result because the USD 500,000 million dashboard reserve is a
hypothetical scenario input, not an official policy limit, and no intervention outcome
exists. The product reports observed crossings and modeled future gaps separately when
an analyst supplies a defensible threshold; it does not claim avoided losses.
