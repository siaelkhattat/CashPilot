"""Advisory-only treasury alerts for modeled scenarios and forecast freshness."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

from cashpilot.scenarios import ScenarioResult


@dataclass(frozen=True)
class Alert:
    code: str
    severity: str
    title: str
    message: str
    effective_date: date | None = None
    advisory_only: bool = True


def evaluate_alerts(
    scenario: ScenarioResult,
    forecast_origin: date,
    as_of_date: date,
    stale_after_days: int = 10,
    empirical_coverage: dict[str, float] | None = None,
    nominal_coverage: float = 0.90,
) -> list[Alert]:
    alerts: list[Alert] = []
    age_days = (as_of_date - forecast_origin).days
    if age_days > stale_after_days:
        alerts.append(
            Alert(
                code="STALE_FORECAST",
                severity="warning",
                title="Forecast refresh overdue",
                message=(
                    f"Forecast origin is {age_days} days old; refresh before using this view."
                ),
                effective_date=forecast_origin,
            )
        )
    if scenario.first_reserve_breach is not None:
        alerts.append(
            Alert(
                code="RESERVE_BREACH",
                severity="warning",
                title="Modeled reserve breach",
                message=(
                    "Conditional scenario falls below the user-entered reserve; maximum "
                    f"gap is {scenario.maximum_reserve_gap:,.0f} USD millions."
                ),
                effective_date=scenario.first_reserve_breach.date(),
            )
        )
    if scenario.maximum_funding_gap > 0:
        first_negative = scenario.path.loc[
            scenario.path["funding_gap_to_zero"] > 0, "forecast_date"
        ].iloc[0]
        alerts.append(
            Alert(
                code="NEGATIVE_CASH",
                severity="critical",
                title="Modeled negative cash",
                message=(
                    "Conditional scenario requires up to "
                    f"{scenario.maximum_funding_gap:,.0f} USD millions to reach zero."
                ),
                effective_date=pd.Timestamp(first_negative).date(),
            )
        )
    if empirical_coverage and any(
        value < nominal_coverage - 0.05 for value in empirical_coverage.values()
    ):
        details = ", ".join(f"{target} {value:.1%}" for target, value in empirical_coverage.items())
        alerts.append(
            Alert(
                code="INTERVAL_UNDERCOVERAGE",
                severity="info",
                title="Forecast intervals under-covered",
                message=(
                    f"Nominal {nominal_coverage:.0%} intervals achieved {details} on the "
                    "untouched test; treat bands as limited-sample guidance."
                ),
            )
        )
    return alerts
