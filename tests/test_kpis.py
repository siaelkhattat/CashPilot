import pandas as pd

from cashpilot.kpis import calculate_supported_kpis


def test_supported_and_unavailable_kpis_are_separated() -> None:
    daily = pd.DataFrame({"record_date": pd.to_datetime(["2026-01-02"]), "closing_cash": [100.0]})
    weekly = pd.DataFrame({"inflows": [50.0], "outflows": [40.0], "net_cash_flow": [10.0]})
    forecast = pd.DataFrame(
        {
            "inflows": [60.0, 70.0],
            "outflows": [50.0, 65.0],
            "net_cash_flow": [10.0, 5.0],
            "projected_cash": [110.0, 115.0],
        }
    )

    result = calculate_supported_kpis(daily, weekly, forecast, reserve_gap=3.0)

    assert result["last_observed_cash"] == 100.0
    assert result["forecast_13_week_total_net_flow"] == 15.0
    assert result["forecast_minimum_projected_cash"] == 110.0
    assert result["scenario_maximum_reserve_gap"] == 3.0
    assert "DSO" in result["unavailable"]
    assert "working_capital" in result["unavailable"]
