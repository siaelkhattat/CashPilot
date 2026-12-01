"""Regenerate alerts, KPIs, and local reports from current forecast artifacts."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import date
from pathlib import Path

import pandas as pd

from cashpilot.alerts import evaluate_alerts
from cashpilot.kpis import calculate_supported_kpis
from cashpilot.reporting import generate_reports
from cashpilot.scenarios import PRESETS, run_scenario
from cashpilot.storage import load_daily_facts
from cashpilot.treasury import aggregate_weekly


def refresh_reports(
    database: Path,
    artifacts_dir: Path,
    output_root: Path,
    minimum_reserve: float,
) -> dict[str, object]:
    daily = load_daily_facts(database)
    weekly = aggregate_weekly(daily)
    forecast = pd.read_csv(artifacts_dir / "forecast.csv", parse_dates=["forecast_date"])
    metrics = pd.read_csv(artifacts_dir / "model_metrics.csv")
    metadata = json.loads((artifacts_dir / "model_metadata.json").read_text(encoding="utf-8"))
    scenario = run_scenario(
        forecast,
        float(daily.iloc[-1]["closing_cash"]),
        minimum_reserve,
        PRESETS["Base"],
    )
    origin = date.fromisoformat(metadata["forecast_origin_observed_date"])
    coverage = metadata["uncertainty"]["empirical_untouched_test_coverage"]
    alerts = evaluate_alerts(
        scenario,
        forecast_origin=origin,
        as_of_date=date.today(),
        empirical_coverage={key: float(value) for key, value in coverage.items()},
        nominal_coverage=float(metadata["config"]["interval_level"]),
    )
    kpis = calculate_supported_kpis(daily, weekly, forecast, scenario.maximum_reserve_gap)
    paths = generate_reports(
        output_root,
        daily,
        weekly,
        forecast,
        metrics,
        kpis,
        alerts,
        f"report-only-{uuid.uuid4()}",
        origin.isoformat(),
    )
    return {
        "alert_count": len(alerts),
        "excel": str(paths.excel),
        "pdf": str(paths.pdf),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("data/cashpilot.sqlite"))
    parser.add_argument("--artifacts-dir", type=Path, default=Path("reports/generated"))
    parser.add_argument("--output-root", type=Path, default=Path("output"))
    parser.add_argument("--minimum-reserve", type=float, default=0.0)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = refresh_reports(
        args.database, args.artifacts_dir, args.output_root, args.minimum_reserve
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
