"""Lightweight exploratory diagnostics that do not alter source time series."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _series_diagnostics(series: pd.Series) -> dict[str, object]:
    quantiles = series.quantile([0.0, 0.25, 0.5, 0.75, 1.0])
    q1, q3 = quantiles.loc[0.25], quantiles.loc[0.75]
    iqr = q3 - q1
    outliers = (series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)
    return {
        "count": int(series.count()),
        "mean": float(series.mean()),
        "standard_deviation": float(series.std()),
        "min": float(quantiles.loc[0.0]),
        "q1": float(q1),
        "median": float(quantiles.loc[0.5]),
        "q3": float(q3),
        "max": float(quantiles.loc[1.0]),
        "iqr_outlier_count": int(outliers.sum()),
        "autocorrelation": {
            str(lag): (None if pd.isna(value := series.autocorr(lag=lag)) else float(value))
            for lag in (1, 4, 13, 26, 52)
            if lag < len(series)
        },
    }


def build_eda_summary(daily: pd.DataFrame, weekly: pd.DataFrame) -> dict[str, object]:
    ordered = daily.sort_values("record_date")
    dates = pd.DatetimeIndex(ordered["record_date"])
    expected_business_days = pd.date_range(dates.min(), dates.max(), freq="B")
    missing_business_days = expected_business_days.difference(dates)
    return {
        "frequency": {
            "source_grain": "Treasury reporting day",
            "modeling_grain": "Friday-ending weekly sums / observed balances",
            "missing_period_policy": (
                "Do not fill; a missing report is not evidence of zero cash flow."
            ),
            "first_date": dates.min().strftime("%Y-%m-%d"),
            "last_date": dates.max().strftime("%Y-%m-%d"),
            "reporting_day_count": len(dates),
            "missing_weekday_count_including_federal_holidays": len(missing_business_days),
        },
        "daily": {
            target: _series_diagnostics(ordered[target])
            for target in ("inflows", "outflows", "net_cash_flow", "closing_cash")
        },
        "weekly": {
            target: _series_diagnostics(weekly[target])
            for target in ("inflows", "outflows", "net_cash_flow", "closing_cash")
        },
        "limitations": [
            "IQR flags indicate unusual magnitudes for review; they are not fraud labels.",
            "Simple autocorrelation is descriptive and does not establish stationarity.",
            "Federal holidays are included in the missing-weekday count and are not data defects.",
            "A structural source-format break limits normalized analysis to 2022-04-18 onward.",
        ],
    }


def write_eda_summary(summary: dict[str, object], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
