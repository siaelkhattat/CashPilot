import math

import pandas as pd

from cashpilot.forecasting import (
    ForecastConfig,
    _prediction_rows,
    forecast_naive,
    forecast_seasonal_naive,
    metric_values,
    validation_origins,
)


def test_metrics_define_bias_as_forecast_minus_actual() -> None:
    metrics = metric_values(pd.Series([10.0, 20.0]), pd.Series([12.0, 16.0]))

    assert metrics["mae"] == 3.0
    assert math.isclose(metrics["rmse"], math.sqrt(10))
    assert metrics["wape"] == 0.2
    assert metrics["bias"] == -1.0


def test_wape_is_undefined_for_zero_absolute_actual_sum() -> None:
    assert metric_values(pd.Series([0.0, 0.0]), pd.Series([1.0, 2.0]))["wape"] is None


def test_baselines_use_training_history_only() -> None:
    training = pd.Series(range(1, 105), dtype=float)
    config = ForecastConfig()

    assert forecast_naive(training, 3, config).tolist() == [104.0, 104.0, 104.0]
    assert forecast_seasonal_naive(training, 3, config).tolist() == [53.0, 54.0, 55.0]


def test_validation_origins_precede_untouched_test() -> None:
    config = ForecastConfig()
    origins = validation_origins(241, config)

    assert origins == [176, 189, 202, 215]
    assert origins[-1] + config.horizon == 228
    assert 241 - config.final_test_horizon == 228


def test_prediction_horizon_starts_after_training_cutoff() -> None:
    weekly = pd.DataFrame(
        {
            "week_ending": pd.date_range("2022-01-07", periods=20, freq="W-FRI"),
            "inflows": range(100, 120),
        }
    )
    config = ForecastConfig(horizon=3)

    rows = _prediction_rows(weekly, "inflows", "naive", origin=10, config=config)

    assert [row["actual"] for row in rows] == [110.0, 111.0, 112.0]
    assert [row["forecast"] for row in rows] == [109.0, 109.0, 109.0]
    assert rows[0]["origin_date"] == weekly.iloc[9]["week_ending"]
    assert rows[0]["forecast_date"] == weekly.iloc[10]["week_ending"]
    assert [row["horizon_week"] for row in rows] == [1, 2, 3]
