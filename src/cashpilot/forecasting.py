"""Leakage-safe weekly cash-flow backtesting and forecasting."""

from __future__ import annotations

import argparse
import json
import warnings
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import adfuller

from cashpilot.storage import load_daily_facts
from cashpilot.treasury import aggregate_weekly
from cashpilot.visualization import write_forecast_svg

TARGETS = ("inflows", "outflows")
MODEL_NAMES = ("naive", "seasonal_naive_52", "ets_additive_52", "sarima_101_100_13")


@dataclass(frozen=True)
class ForecastConfig:
    horizon: int = 13
    final_test_horizon: int = 13
    validation_folds: int = 4
    validation_step: int = 13
    minimum_training_weeks: int = 130
    seasonal_period: int = 52
    interval_level: float = 0.90
    simulation_count: int = 5_000
    random_seed: int = 42


def forecast_naive(train: pd.Series, horizon: int, _: ForecastConfig) -> np.ndarray:
    return np.repeat(float(train.iloc[-1]), horizon)


def forecast_seasonal_naive(train: pd.Series, horizon: int, config: ForecastConfig) -> np.ndarray:
    if len(train) < config.seasonal_period:
        raise ValueError("Seasonal naive requires at least one full seasonal period")
    season = train.iloc[-config.seasonal_period :].to_numpy(dtype=float)
    return np.resize(season, horizon)


def forecast_ets(train: pd.Series, horizon: int, config: ForecastConfig) -> np.ndarray:
    if len(train) < 2 * config.seasonal_period:
        raise ValueError("Seasonal ETS requires at least two full seasonal periods")
    model = ExponentialSmoothing(
        train.to_numpy(dtype=float),
        trend="add",
        damped_trend=True,
        seasonal="add",
        seasonal_periods=config.seasonal_period,
        initialization_method="estimated",
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fitted = model.fit(optimized=True, use_brute=False)
    return np.asarray(fitted.forecast(horizon), dtype=float)


def forecast_sarima(train: pd.Series, horizon: int, _: ForecastConfig) -> np.ndarray:
    values = train.to_numpy(dtype=float)
    center = float(values.mean())
    scale = float(values.std(ddof=0)) or 1.0
    transformed = (values - center) / scale
    model = SARIMAX(
        transformed,
        order=(1, 0, 1),
        seasonal_order=(1, 0, 0, 13),
        trend="c",
        enforce_stationarity=False,
        enforce_invertibility=False,
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fitted = model.fit(disp=False, maxiter=200)
    return np.asarray(fitted.forecast(horizon), dtype=float) * scale + center


MODEL_FUNCTIONS: dict[str, Callable[[pd.Series, int, ForecastConfig], np.ndarray]] = {
    "naive": forecast_naive,
    "seasonal_naive_52": forecast_seasonal_naive,
    "ets_additive_52": forecast_ets,
    "sarima_101_100_13": forecast_sarima,
}


def metric_values(actual: pd.Series, forecast: pd.Series) -> dict[str, float | None]:
    errors = forecast.to_numpy(dtype=float) - actual.to_numpy(dtype=float)
    denominator = float(np.abs(actual.to_numpy(dtype=float)).sum())
    return {
        "mae": float(np.abs(errors).mean()),
        "rmse": float(np.sqrt(np.square(errors).mean())),
        "wape": None if denominator == 0 else float(np.abs(errors).sum() / denominator),
        "bias": float(errors.mean()),
    }


def summarize_predictions(predictions: pd.DataFrame, split: str) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    group_columns = ["target", "model"]
    for keys, group in predictions.groupby(group_columns, sort=True):
        rows.append(
            {
                "split": split,
                "target": keys[0],
                "model": keys[1],
                "horizon_week": 0,
                "observation_count": len(group),
                **metric_values(group["actual"], group["forecast"]),
            }
        )
        for horizon_week, horizon_group in group.groupby("horizon_week", sort=True):
            rows.append(
                {
                    "split": split,
                    "target": keys[0],
                    "model": keys[1],
                    "horizon_week": int(horizon_week),
                    "observation_count": len(horizon_group),
                    **metric_values(horizon_group["actual"], horizon_group["forecast"]),
                }
            )
    return pd.DataFrame(rows)


def validation_origins(series_length: int, config: ForecastConfig) -> list[int]:
    test_start = series_length - config.final_test_horizon
    latest = test_start - config.horizon
    origins = [
        latest - config.validation_step * offset
        for offset in reversed(range(config.validation_folds))
    ]
    if not origins or origins[0] < config.minimum_training_weeks:
        raise ValueError(
            "Insufficient history for configured rolling validation and untouched test"
        )
    return origins


def _prediction_rows(
    weekly: pd.DataFrame,
    target: str,
    model_name: str,
    origin: int,
    config: ForecastConfig,
) -> list[dict[str, object]]:
    train = weekly[target].iloc[:origin]
    actual = weekly[target].iloc[origin : origin + config.horizon]
    forecasts = MODEL_FUNCTIONS[model_name](train, len(actual), config)
    origin_date = pd.Timestamp(weekly["week_ending"].iloc[origin - 1])
    return [
        {
            "target": target,
            "model": model_name,
            "origin_date": origin_date,
            "forecast_date": pd.Timestamp(weekly["week_ending"].iloc[origin + index]),
            "horizon_week": index + 1,
            "actual": float(actual.iloc[index]),
            "forecast": float(max(0.0, value)),
        }
        for index, value in enumerate(forecasts)
    ]


def rolling_backtest(weekly: pd.DataFrame, config: ForecastConfig) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for origin in validation_origins(len(weekly), config):
        for target in TARGETS:
            for model_name in MODEL_NAMES:
                rows.extend(_prediction_rows(weekly, target, model_name, origin, config))
    return pd.DataFrame(rows)


def select_models(validation_metrics: pd.DataFrame) -> dict[str, str]:
    overall = validation_metrics.loc[validation_metrics["horizon_week"].eq(0)].copy()
    if overall["wape"].isna().any():
        raise ValueError("WAPE is undefined for at least one positive flow target")
    selected: dict[str, str] = {}
    for target, group in overall.groupby("target"):
        winner = group.sort_values(["wape", "mae", "model"]).iloc[0]
        selected[str(target)] = str(winner["model"])
    return selected


def final_test_predictions(
    weekly: pd.DataFrame, selected: dict[str, str], config: ForecastConfig
) -> pd.DataFrame:
    origin = len(weekly) - config.final_test_horizon
    rows: list[dict[str, object]] = []
    for target in TARGETS:
        comparison_models = list(dict.fromkeys([selected[target], "naive", "seasonal_naive_52"]))
        for model_name in comparison_models:
            rows.extend(_prediction_rows(weekly, target, model_name, origin, config))
    return pd.DataFrame(rows)


def stationarity_diagnostics(weekly: pd.DataFrame, config: ForecastConfig) -> dict[str, object]:
    training = weekly.iloc[: -config.final_test_horizon]
    result: dict[str, object] = {}
    for target in (*TARGETS, "net_cash_flow"):
        statistic, pvalue, used_lag, observations, critical_values, _ = adfuller(
            training[target].to_numpy(dtype=float), autolag="AIC", result_object=False
        )
        result[target] = {
            "training_observations": len(training),
            "adf_statistic": float(statistic),
            "p_value": float(pvalue),
            "used_lag": int(used_lag),
            "nobs": int(observations),
            "critical_values": {key: float(value) for key, value in critical_values.items()},
            "interpretation": (
                "reject unit-root null at 5%"
                if pvalue < 0.05
                else "do not reject unit-root null at 5%"
            ),
        }
    return result


def _selected_residual_pairs(validation: pd.DataFrame, selected: dict[str, str]) -> pd.DataFrame:
    parts = []
    for target in TARGETS:
        part = validation.loc[
            (validation["target"] == target) & (validation["model"] == selected[target]),
            ["origin_date", "forecast_date", "horizon_week", "actual", "forecast"],
        ].copy()
        part[f"{target}_residual"] = part["actual"] - part["forecast"]
        parts.append(
            part.drop(columns=["actual", "forecast"]).rename(
                columns={"origin_date": "origin_date", "forecast_date": "forecast_date"}
            )
        )
    return parts[0].merge(parts[1], on=["origin_date", "forecast_date", "horizon_week"])


def future_forecast(
    weekly: pd.DataFrame,
    validation: pd.DataFrame,
    selected: dict[str, str],
    config: ForecastConfig,
) -> tuple[pd.DataFrame, dict[str, float]]:
    point: dict[str, np.ndarray] = {}
    for target in TARGETS:
        point[target] = np.maximum(
            0.0,
            MODEL_FUNCTIONS[selected[target]](weekly[target], config.horizon, config),
        )
    residual_pairs = _selected_residual_pairs(validation, selected)
    if residual_pairs.empty:
        raise ValueError("Selected-model validation residuals are unavailable")
    rng = np.random.default_rng(config.random_seed)
    samples = rng.integers(0, len(residual_pairs), size=(config.simulation_count, config.horizon))
    inflow_residuals = residual_pairs["inflows_residual"].to_numpy()[samples]
    outflow_residuals = residual_pairs["outflows_residual"].to_numpy()[samples]
    simulated_inflows = np.maximum(0.0, point["inflows"] + inflow_residuals)
    simulated_outflows = np.maximum(0.0, point["outflows"] + outflow_residuals)
    simulated_net = simulated_inflows - simulated_outflows
    starting_cash = float(weekly.iloc[-1]["closing_cash"])
    simulated_cash = starting_cash + np.cumsum(simulated_net, axis=1)

    alpha = (1.0 - config.interval_level) / 2.0
    lower_quantile, upper_quantile = alpha, 1.0 - alpha
    last_week = pd.Timestamp(weekly.iloc[-1]["week_ending"])
    forecast_dates = pd.date_range(
        last_week + pd.offsets.Week(weekday=4), periods=config.horizon, freq="W-FRI"
    )
    point_net = point["inflows"] - point["outflows"]
    point_cash = starting_cash + np.cumsum(point_net)
    forecast = pd.DataFrame(
        {
            "forecast_date": forecast_dates,
            "horizon_week": np.arange(1, config.horizon + 1),
            "inflows": point["inflows"],
            "inflows_lower": np.quantile(simulated_inflows, lower_quantile, axis=0),
            "inflows_upper": np.quantile(simulated_inflows, upper_quantile, axis=0),
            "outflows": point["outflows"],
            "outflows_lower": np.quantile(simulated_outflows, lower_quantile, axis=0),
            "outflows_upper": np.quantile(simulated_outflows, upper_quantile, axis=0),
            "net_cash_flow": point_net,
            "projected_cash": point_cash,
            "projected_cash_lower": np.quantile(simulated_cash, lower_quantile, axis=0),
            "projected_cash_upper": np.quantile(simulated_cash, upper_quantile, axis=0),
            "currency": "USD",
            "unit": "USD millions",
            "is_observed": False,
        }
    )
    diagnostics = {
        "starting_observed_cash": starting_cash,
        "residual_pair_count": float(len(residual_pairs)),
        "simulation_count": float(config.simulation_count),
        "interval_level": config.interval_level,
    }
    return forecast, diagnostics


def empirical_test_coverage(
    test: pd.DataFrame, validation: pd.DataFrame, selected: dict[str, str], config: ForecastConfig
) -> dict[str, float]:
    alpha = (1.0 - config.interval_level) / 2.0
    coverage: dict[str, float] = {}
    for target in TARGETS:
        residuals = (
            validation.loc[
                (validation["target"] == target) & (validation["model"] == selected[target]),
                "actual",
            ].to_numpy()
            - validation.loc[
                (validation["target"] == target) & (validation["model"] == selected[target]),
                "forecast",
            ].to_numpy()
        )
        lower_error, upper_error = np.quantile(residuals, [alpha, 1.0 - alpha])
        selected_test = test.loc[(test["target"] == target) & (test["model"] == selected[target])]
        lower = selected_test["forecast"] + lower_error
        upper = selected_test["forecast"] + upper_error
        coverage[target] = float(
            ((selected_test["actual"] >= lower) & (selected_test["actual"] <= upper)).mean()
        )
    return coverage


def run_forecast(
    database: Path, output_dir: Path, config: ForecastConfig | None = None
) -> dict[str, object]:
    config = config or ForecastConfig()
    daily = load_daily_facts(database)
    weekly = aggregate_weekly(daily)
    if len(weekly) < config.minimum_training_weeks + 2 * config.horizon:
        raise ValueError("Insufficient weekly history for the configured evaluation")

    validation = rolling_backtest(weekly, config)
    validation_metrics = summarize_predictions(validation, "validation")
    selected = select_models(validation_metrics)
    test = final_test_predictions(weekly, selected, config)
    test_metrics = summarize_predictions(test, "test")
    forecast, uncertainty = future_forecast(weekly, validation, selected, config)
    coverage = empirical_test_coverage(test, validation, selected, config)
    diagnostics = stationarity_diagnostics(weekly, config)
    origin_indexes = validation_origins(len(weekly), config)

    output_dir.mkdir(parents=True, exist_ok=True)
    validation.to_csv(output_dir / "validation_predictions.csv", index=False)
    test.to_csv(output_dir / "test_predictions.csv", index=False)
    pd.concat([validation_metrics, test_metrics], ignore_index=True).to_csv(
        output_dir / "model_metrics.csv", index=False
    )
    forecast.to_csv(output_dir / "forecast.csv", index=False)
    write_forecast_svg(weekly, forecast, output_dir / "forecast.svg")
    metadata = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "config": asdict(config),
        "forecast_origin_observed_date": pd.Timestamp(weekly.iloc[-1]["period_end"]).strftime(
            "%Y-%m-%d"
        ),
        "last_model_week_ending": pd.Timestamp(weekly.iloc[-1]["week_ending"]).strftime("%Y-%m-%d"),
        "selected_models_from_validation_only": selected,
        "validation_training_cutoffs": [
            pd.Timestamp(weekly.iloc[index - 1]["week_ending"]).strftime("%Y-%m-%d")
            for index in origin_indexes
        ],
        "final_untouched_test_period": {
            "start_week_ending": pd.Timestamp(
                weekly.iloc[-config.final_test_horizon]["week_ending"]
            ).strftime("%Y-%m-%d"),
            "end_week_ending": pd.Timestamp(weekly.iloc[-1]["week_ending"]).strftime("%Y-%m-%d"),
            "weeks": config.final_test_horizon,
            "used_for_model_selection": False,
        },
        "software": {
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "statsmodels": statsmodels.__version__,
        },
        "stationarity_diagnostics_training_only": diagnostics,
        "uncertainty": {
            **uncertainty,
            "empirical_untouched_test_coverage": coverage,
            "method": (
                "Monte Carlo sampling of paired inflow/outflow validation residuals; "
                "negative simulated flow magnitudes truncated at zero"
            ),
            "limitations": (
                "Intervals use 52 selected-model validation residual pairs, assume "
                "week-to-week residual independence, and are not guaranteed calibrated."
            ),
        },
        "data_scope": {
            "weekly_observations": len(weekly),
            "currency": "USD",
            "unit": "USD millions",
            "source": "U.S. Treasury Daily Treasury Statement",
        },
    }
    (output_dir / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    overall_metrics = pd.concat([validation_metrics, test_metrics], ignore_index=True)
    overall_metrics = overall_metrics.loc[overall_metrics["horizon_week"].eq(0)]
    return {
        "selected_models": selected,
        "forecast_origin": metadata["forecast_origin_observed_date"],
        "validation_origins": [
            pd.Timestamp(weekly.iloc[index - 1]["week_ending"]).strftime("%Y-%m-%d")
            for index in origin_indexes
        ],
        "untouched_test_weeks": config.final_test_horizon,
        "metrics": overall_metrics.to_dict(orient="records"),
        "coverage": coverage,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("data/cashpilot.sqlite"))
    parser.add_argument("--output-dir", type=Path, default=Path("reports/generated"))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_forecast(args.database, args.output_dir)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
