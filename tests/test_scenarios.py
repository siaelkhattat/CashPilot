import pandas as pd
import pytest

from cashpilot.scenarios import ScenarioAssumptions, run_scenario


def artificial_forecast() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "forecast_date": pd.date_range("2026-01-02", periods=3, freq="W-FRI"),
            "inflows": [100.0, 100.0, 100.0],
            "outflows": [80.0, 120.0, 100.0],
        }
    )


def test_scenario_financial_identities_and_reserve_gap() -> None:
    result = run_scenario(
        artificial_forecast(),
        starting_cash=50,
        minimum_reserve=60,
        assumptions=ScenarioAssumptions(name="Base"),
    )

    assert result.path["net_cash_flow"].tolist() == [20.0, -20.0, 0.0]
    assert result.path["opening_cash"].tolist() == [50.0, 70.0, 50.0]
    assert result.path["closing_cash"].tolist() == [70.0, 50.0, 50.0]
    assert result.maximum_reserve_gap == 10.0
    assert result.first_reserve_breach == pd.Timestamp("2026-01-09")
    assert result.maximum_funding_gap == 0.0


def test_delayed_receipts_shift_once_without_double_counting() -> None:
    result = run_scenario(
        artificial_forecast(),
        starting_cash=0,
        minimum_reserve=0,
        assumptions=ScenarioAssumptions(
            name="Delay", delayed_inflow_share=0.5, inflow_delay_weeks=1
        ),
    )

    assert result.path["inflows"].tolist() == [50.0, 100.0, 100.0]
    assert result.path["inflows"].sum() == 250.0
    assert result.deferred_inflows_beyond_horizon == 50.0


def test_explicit_financing_is_included_once() -> None:
    result = run_scenario(
        artificial_forecast(),
        starting_cash=0,
        minimum_reserve=0,
        assumptions=ScenarioAssumptions(
            name="Finance", financing_inflows={2: 25}, financing_outflows={3: 5}
        ),
    )

    assert result.path["net_cash_flow"].tolist() == [20.0, 5.0, -5.0]


def test_invalid_financing_week_fails() -> None:
    with pytest.raises(ValueError, match="inside"):
        run_scenario(
            artificial_forecast(),
            starting_cash=0,
            minimum_reserve=0,
            assumptions=ScenarioAssumptions(name="Bad", financing_inflows={4: 1}),
        )
