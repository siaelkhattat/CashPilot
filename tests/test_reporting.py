from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from pypdf import PdfReader

from cashpilot.kpis import calculate_supported_kpis
from cashpilot.reporting import generate_reports


def test_reports_have_expected_structure(tmp_path: Path) -> None:
    dates = pd.date_range("2026-01-02", periods=13, freq="W-FRI")
    daily = pd.DataFrame(
        {
            "record_date": dates,
            "closing_cash": [1_000.0 + index * 5 for index in range(13)],
        }
    )
    weekly = pd.DataFrame(
        {
            "week_ending": dates,
            "inflows": [100.0] * 13,
            "outflows": [95.0] * 13,
            "net_cash_flow": [5.0] * 13,
        }
    )
    forecast = pd.DataFrame(
        {
            "forecast_date": dates,
            "inflows": [100.0] * 13,
            "outflows": [95.0] * 13,
            "net_cash_flow": [5.0] * 13,
            "projected_cash": [1_065.0 + index * 5 for index in range(13)],
            "projected_cash_lower": [1_050.0 + index * 4 for index in range(13)],
            "projected_cash_upper": [1_080.0 + index * 6 for index in range(13)],
        }
    )
    metrics = pd.DataFrame(
        [
            {
                "split": "test",
                "target": target,
                "model": "seasonal_naive_52",
                "horizon_week": 0,
                "wape": 0.12,
                "mae": 10.0,
                "bias": -2.0,
            }
            for target in ("inflows", "outflows")
        ]
    )
    kpis = calculate_supported_kpis(daily, weekly, forecast, 0.0)

    paths = generate_reports(
        tmp_path,
        daily,
        weekly,
        forecast,
        metrics,
        kpis,
        [],
        "explicit-artificial-run",
        "2026-01-01",
    )

    workbook = load_workbook(paths.excel, read_only=True)
    assert set(workbook.sheetnames) == {
        "Executive Summary",
        "Forecast",
        "Model Metrics",
        "Advisory Alerts",
        "Weekly Cash",
        "Daily Cash",
        "Unavailable KPIs",
    }
    reader = PdfReader(paths.pdf)
    assert len(reader.pages) >= 2
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "CashPilot Treasury Report" in text
    assert "Limitations and provenance" in text
