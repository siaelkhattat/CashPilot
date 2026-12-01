"""Run the complete local CashPilot workflow with durable status logging."""

from __future__ import annotations

import argparse
import json
import time
import uuid
from datetime import date
from pathlib import Path

import pandas as pd

from cashpilot.alerts import evaluate_alerts
from cashpilot.anomaly import run_anomaly_review
from cashpilot.forecasting import run_forecast
from cashpilot.importing import run_import
from cashpilot.kpis import calculate_supported_kpis
from cashpilot.reporting import generate_reports
from cashpilot.runlog import finish_run, start_run, update_stage
from cashpilot.scenarios import PRESETS, run_scenario
from cashpilot.storage import load_daily_facts
from cashpilot.treasury import aggregate_weekly


def run_workflow(
    source: Path,
    database: Path = Path("data/cashpilot.sqlite"),
    artifacts_dir: Path = Path("reports/generated"),
    output_root: Path = Path("output"),
    minimum_reserve: float = 0.0,
) -> dict[str, object]:
    run_id = str(uuid.uuid4())
    started = time.perf_counter()
    stage = "initializing"
    start_run(database, run_id, source)
    try:
        stage = "importing"
        update_stage(database, run_id, stage)
        import_result = run_import(
            source=source,
            database=database,
            quarantine=Path("data/quarantine/rejected_rows.csv"),
            processed_dir=Path("data/processed"),
            reports_dir=artifacts_dir,
        )

        stage = "forecasting"
        update_stage(database, run_id, stage)
        forecast_result = run_forecast(database, artifacts_dir)
        stage = "anomaly_review"
        update_stage(database, run_id, stage)
        anomaly_result = run_anomaly_review(database, artifacts_dir / "anomalies.csv")
        daily = load_daily_facts(database)
        weekly = aggregate_weekly(daily)
        forecast = pd.read_csv(artifacts_dir / "forecast.csv", parse_dates=["forecast_date"])
        metrics = pd.read_csv(artifacts_dir / "model_metrics.csv")
        metadata = json.loads((artifacts_dir / "model_metadata.json").read_text(encoding="utf-8"))

        stage = "evaluating_alerts"
        update_stage(database, run_id, stage)
        scenario = run_scenario(
            forecast,
            starting_cash=float(daily.iloc[-1]["closing_cash"]),
            minimum_reserve=minimum_reserve,
            assumptions=PRESETS["Base"],
        )
        coverage = metadata["uncertainty"]["empirical_untouched_test_coverage"]
        forecast_origin = date.fromisoformat(metadata["forecast_origin_observed_date"])
        alerts = evaluate_alerts(
            scenario,
            forecast_origin=forecast_origin,
            as_of_date=date.today(),
            empirical_coverage={key: float(value) for key, value in coverage.items()},
            nominal_coverage=float(metadata["config"]["interval_level"]),
        )
        kpis = calculate_supported_kpis(daily, weekly, forecast, scenario.maximum_reserve_gap)
        (artifacts_dir / "alerts.json").write_text(
            json.dumps([alert.__dict__ for alert in alerts], indent=2, default=str) + "\n",
            encoding="utf-8",
        )
        (artifacts_dir / "kpis.json").write_text(
            json.dumps(kpis, indent=2) + "\n", encoding="utf-8"
        )

        stage = "reporting"
        update_stage(database, run_id, stage)
        report_paths = generate_reports(
            output_root,
            daily,
            weekly,
            forecast,
            metrics,
            kpis,
            alerts,
            run_id,
            forecast_origin.isoformat(),
        )
        duration = time.perf_counter() - started
        result = {
            "run_id": run_id,
            "status": "succeeded",
            "duration_seconds": duration,
            "import": import_result,
            "forecast": forecast_result,
            "anomaly_review": anomaly_result,
            "alert_count": len(alerts),
            "reports": {
                "excel": str(report_paths.excel),
                "pdf": str(report_paths.pdf),
            },
        }
        finish_run(database, run_id, "succeeded", "completed", duration, result=result)
        (artifacts_dir / "workflow_summary.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
        return result
    except Exception as error:
        duration = time.perf_counter() - started
        finish_run(database, run_id, "failed", stage, duration, error=error)
        raise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--database", type=Path, default=Path("data/cashpilot.sqlite"))
    parser.add_argument("--artifacts-dir", type=Path, default=Path("reports/generated"))
    parser.add_argument("--output-root", type=Path, default=Path("output"))
    parser.add_argument("--minimum-reserve", type=float, default=0.0)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_workflow(
        args.source,
        args.database,
        args.artifacts_dir,
        args.output_root,
        args.minimum_reserve,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
