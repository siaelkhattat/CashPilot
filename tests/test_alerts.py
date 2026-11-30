from datetime import date

from cashpilot.alerts import evaluate_alerts
from cashpilot.scenarios import ScenarioAssumptions, run_scenario
from tests.test_scenarios import artificial_forecast


def test_alerts_distinguish_stale_reserve_negative_and_calibration() -> None:
    forecast = artificial_forecast()
    forecast["outflows"] = 200.0
    scenario = run_scenario(
        forecast,
        starting_cash=50,
        minimum_reserve=40,
        assumptions=ScenarioAssumptions(name="Stress"),
    )

    alerts = evaluate_alerts(
        scenario,
        forecast_origin=date(2026, 1, 1),
        as_of_date=date(2026, 1, 20),
        empirical_coverage={"inflows": 0.77, "outflows": 0.69},
    )

    assert {alert.code for alert in alerts} == {
        "STALE_FORECAST",
        "RESERVE_BREACH",
        "NEGATIVE_CASH",
        "INTERVAL_UNDERCOVERAGE",
    }
    assert all(alert.advisory_only for alert in alerts)


def test_fresh_well_funded_scenario_has_no_liquidity_alert() -> None:
    scenario = run_scenario(
        artificial_forecast(),
        starting_cash=1_000,
        minimum_reserve=100,
        assumptions=ScenarioAssumptions(name="Base"),
    )
    alerts = evaluate_alerts(
        scenario,
        forecast_origin=date(2026, 1, 15),
        as_of_date=date(2026, 1, 20),
    )
    assert alerts == []
