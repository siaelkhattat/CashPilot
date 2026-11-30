"""Treasury aggregation and financial identity checks."""

from __future__ import annotations

import pandas as pd


def aggregate_weekly(daily: pd.DataFrame) -> pd.DataFrame:
    """Aggregate observed reporting days into Friday-ending weeks.

    Missing reporting days are not filled. Opening/closing balances are observed first
    and last balances, while flows are summed over rows actually reported.
    """

    if daily.empty:
        return pd.DataFrame()
    required = {
        "record_date",
        "opening_cash",
        "inflows",
        "outflows",
        "net_cash_flow",
        "closing_cash",
    }
    missing = required - set(daily.columns)
    if missing:
        raise ValueError(f"Missing daily fact columns: {', '.join(sorted(missing))}")

    ordered = daily.sort_values("record_date").set_index("record_date")
    weekly = ordered.resample("W-FRI").agg(
        period_start=("opening_cash", lambda series: series.index.min()),
        period_end=("closing_cash", lambda series: series.index.max()),
        opening_cash=("opening_cash", "first"),
        inflows=("inflows", "sum"),
        outflows=("outflows", "sum"),
        net_cash_flow=("net_cash_flow", "sum"),
        closing_cash=("closing_cash", "last"),
        reporting_days=("closing_cash", "count"),
    )
    weekly = weekly.loc[weekly["reporting_days"] > 0].reset_index(names="week_ending")
    weekly["flow_identity_difference"] = weekly["net_cash_flow"] - (
        weekly["inflows"] - weekly["outflows"]
    )
    weekly["balance_reconciliation_difference"] = (
        weekly["closing_cash"] - weekly["opening_cash"] - weekly["net_cash_flow"]
    )
    weekly["currency"] = "USD"
    weekly["unit"] = "USD millions"
    return weekly


def continuity_breaks(daily: pd.DataFrame, tolerance: float = 0.0) -> pd.DataFrame:
    """Return dates whose opening does not match the prior observed closing."""

    ordered = daily.sort_values("record_date").copy()
    ordered["prior_closing_cash"] = ordered["closing_cash"].shift()
    ordered["continuity_difference"] = ordered["opening_cash"] - ordered["prior_closing_cash"]
    return ordered.loc[
        ordered["prior_closing_cash"].notna() & (ordered["continuity_difference"].abs() > tolerance)
    ]


def source_reconciliation_summary(daily: pd.DataFrame) -> dict[str, float | int]:
    differences = daily["reconciliation_difference"]
    return {
        "observation_count": len(daily),
        "exact_reconciliation_count": int(differences.eq(0).sum()),
        "within_rounding_tolerance_count": int(differences.abs().le(1.0).sum()),
        "maximum_absolute_difference": float(differences.abs().max()),
        "continuity_break_count": len(continuity_breaks(daily)),
    }
