"""Explicit cash scenarios built from forecast flows, never historical observations."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class ScenarioAssumptions:
    name: str
    inflow_change_pct: float = 0.0
    outflow_change_pct: float = 0.0
    delayed_inflow_share: float = 0.0
    inflow_delay_weeks: int = 0
    financing_inflows: dict[int, float] = field(default_factory=dict)
    financing_outflows: dict[int, float] = field(default_factory=dict)


@dataclass(frozen=True)
class ScenarioResult:
    path: pd.DataFrame
    minimum_cash: float
    minimum_cash_date: pd.Timestamp
    first_reserve_breach: pd.Timestamp | None
    maximum_reserve_gap: float
    maximum_funding_gap: float
    deferred_inflows_beyond_horizon: float


PRESETS = {
    "Base": ScenarioAssumptions(name="Base"),
    "Optimistic": ScenarioAssumptions(
        name="Optimistic", inflow_change_pct=5.0, outflow_change_pct=-2.0
    ),
    "Pessimistic": ScenarioAssumptions(
        name="Pessimistic",
        inflow_change_pct=-10.0,
        outflow_change_pct=8.0,
        delayed_inflow_share=0.25,
        inflow_delay_weeks=2,
    ),
}


def _validate_assumptions(assumptions: ScenarioAssumptions, horizon: int) -> None:
    if assumptions.inflow_change_pct <= -100:
        raise ValueError("Inflow change cannot reduce flows below zero by construction")
    if assumptions.outflow_change_pct <= -100:
        raise ValueError("Outflow change cannot reduce flows below zero by construction")
    if not 0 <= assumptions.delayed_inflow_share <= 1:
        raise ValueError("Delayed inflow share must be between 0 and 1")
    if assumptions.inflow_delay_weeks < 0:
        raise ValueError("Inflow delay cannot be negative")
    for schedule in (assumptions.financing_inflows, assumptions.financing_outflows):
        if any(week < 1 or week > horizon for week in schedule):
            raise ValueError("Financing schedule week must fall inside the forecast horizon")
        if any(amount < 0 for amount in schedule.values()):
            raise ValueError("Financing magnitudes must be nonnegative")


def run_scenario(
    forecast: pd.DataFrame,
    starting_cash: float,
    minimum_reserve: float,
    assumptions: ScenarioAssumptions,
) -> ScenarioResult:
    """Apply explicit assumptions and return a conditional weekly cash path."""

    required = {"forecast_date", "inflows", "outflows"}
    missing = required - set(forecast.columns)
    if missing:
        raise ValueError(f"Missing forecast columns: {', '.join(sorted(missing))}")
    if forecast.empty:
        raise ValueError("Scenario requires at least one forecast week")
    if minimum_reserve < 0:
        raise ValueError("Minimum reserve must be nonnegative")

    horizon = len(forecast)
    _validate_assumptions(assumptions, horizon)
    path = forecast[["forecast_date", "inflows", "outflows"]].copy().reset_index(drop=True)
    path["forecast_date"] = pd.to_datetime(path["forecast_date"])
    scaled_inflows = path["inflows"].to_numpy(dtype=float) * (
        1.0 + assumptions.inflow_change_pct / 100.0
    )
    path["outflows"] = path["outflows"].astype(float) * (
        1.0 + assumptions.outflow_change_pct / 100.0
    )

    on_time = scaled_inflows * (1.0 - assumptions.delayed_inflow_share)
    delayed = np.zeros(horizon, dtype=float)
    deferred_beyond_horizon = 0.0
    for index, amount in enumerate(scaled_inflows * assumptions.delayed_inflow_share):
        destination = index + assumptions.inflow_delay_weeks
        if destination < horizon:
            delayed[destination] += amount
        else:
            deferred_beyond_horizon += float(amount)
    path["inflows"] = on_time + delayed

    path["financing_inflow"] = [
        assumptions.financing_inflows.get(week, 0.0) for week in range(1, horizon + 1)
    ]
    path["financing_outflow"] = [
        assumptions.financing_outflows.get(week, 0.0) for week in range(1, horizon + 1)
    ]
    path["net_cash_flow"] = (
        path["inflows"] - path["outflows"] + path["financing_inflow"] - path["financing_outflow"]
    )
    path["opening_cash"] = starting_cash + path["net_cash_flow"].cumsum().shift(fill_value=0)
    path["closing_cash"] = path["opening_cash"] + path["net_cash_flow"]
    path["minimum_reserve"] = minimum_reserve
    path["reserve_gap"] = (minimum_reserve - path["closing_cash"]).clip(lower=0)
    path["funding_gap_to_zero"] = (-path["closing_cash"]).clip(lower=0)
    path["scenario"] = assumptions.name
    path["is_observed"] = False
    path["currency"] = "USD"
    path["unit"] = "USD millions"

    minimum_index = path["closing_cash"].idxmin()
    breaches = path.loc[path["reserve_gap"] > 0, "forecast_date"]
    return ScenarioResult(
        path=path,
        minimum_cash=float(path.loc[minimum_index, "closing_cash"]),
        minimum_cash_date=pd.Timestamp(path.loc[minimum_index, "forecast_date"]),
        first_reserve_breach=None if breaches.empty else pd.Timestamp(breaches.iloc[0]),
        maximum_reserve_gap=float(path["reserve_gap"].max()),
        maximum_funding_gap=float(path["funding_gap_to_zero"].max()),
        deferred_inflows_beyond_horizon=deferred_beyond_horizon,
    )
