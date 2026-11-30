import json
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from cashpilot.storage import persist_import


def test_streamlit_dashboard_smoke(tmp_path: Path, monkeypatch) -> None:
    dates = pd.date_range("2025-01-03", periods=30, freq="W-FRI")
    facts = pd.DataFrame(
        {
            "record_date": dates,
            "opening_cash": [1_000.0 + index * 5 for index in range(30)],
            "inflows": [100.0] * 30,
            "outflows": [95.0] * 30,
            "net_cash_flow": [5.0] * 30,
            "closing_cash": [1_005.0 + index * 5 for index in range(30)],
            "reconciliation_difference": [0.0] * 30,
            "currency": ["USD"] * 30,
            "unit": ["USD millions"] * 30,
            "is_observed": [True] * 30,
        }
    )
    source = tmp_path / "explicitly_artificial_ui_fixture.csv"
    source.write_text("fixture\n", encoding="utf-8")
    database = tmp_path / "cashpilot.sqlite"
    persist_import(database, source, len(facts), facts, 0)

    reports = tmp_path / "reports"
    reports.mkdir()
    forecast_dates = pd.date_range(dates[-1] + pd.offsets.Week(weekday=4), periods=13, freq="W-FRI")
    forecast = pd.DataFrame(
        {
            "forecast_date": forecast_dates,
            "horizon_week": range(1, 14),
            "inflows": [100.0] * 13,
            "inflows_lower": [90.0] * 13,
            "inflows_upper": [110.0] * 13,
            "outflows": [95.0] * 13,
            "outflows_lower": [85.0] * 13,
            "outflows_upper": [105.0] * 13,
            "net_cash_flow": [5.0] * 13,
            "projected_cash": [1_155.0 + index * 5 for index in range(13)],
            "projected_cash_lower": [1_140.0 + index * 3 for index in range(13)],
            "projected_cash_upper": [1_170.0 + index * 7 for index in range(13)],
            "currency": ["USD"] * 13,
            "unit": ["USD millions"] * 13,
            "is_observed": [False] * 13,
        }
    )
    forecast.to_csv(reports / "forecast.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "validation",
                "target": target,
                "model": "seasonal_naive_52",
                "horizon_week": 0,
                "observation_count": 52,
                "mae": 10.0,
                "rmse": 12.0,
                "wape": 0.10,
                "bias": -2.0,
            }
            for target in ("inflows", "outflows")
        ]
    ).to_csv(reports / "model_metrics.csv", index=False)
    metadata = {
        "generated_at_utc": "2025-08-01T00:00:00+00:00",
        "forecast_origin_observed_date": dates[-1].strftime("%Y-%m-%d"),
        "selected_models_from_validation_only": {
            "inflows": "seasonal_naive_52",
            "outflows": "seasonal_naive_52",
        },
        "config": {"interval_level": 0.90},
        "uncertainty": {"empirical_untouched_test_coverage": {"inflows": 0.77, "outflows": 0.69}},
    }
    (reports / "model_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    monkeypatch.setenv("CASHPILOT_DATABASE", str(database))
    monkeypatch.setenv("CASHPILOT_REPORTS_DIR", str(reports))

    app_path = Path(__file__).parents[1] / "app/streamlit_app.py"
    app = AppTest.from_file(str(app_path)).run(timeout=30)

    assert not app.exception
    assert app.title[0].value == "CashPilot"
    assert len(app.tabs) == 6
