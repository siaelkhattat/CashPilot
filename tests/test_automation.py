import sqlite3
from pathlib import Path

import pytest

from cashpilot.automation import run_workflow


def test_workflow_fails_closed_and_logs_invalid_source(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "explicitly_artificial_invalid.csv"
    source.write_text("wrong,column\n1,2\n", encoding="utf-8")
    database = tmp_path / "cashpilot.sqlite"

    with pytest.raises(ValueError, match="Missing required source columns"):
        run_workflow(
            source,
            database=database,
            artifacts_dir=tmp_path / "artifacts",
            output_root=tmp_path / "output",
        )

    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT status, current_stage, error_type FROM workflow_runs"
        ).fetchone()
    assert row == ("failed", "importing", "ValueError")
    assert not (tmp_path / "artifacts/forecast.csv").exists()
    assert not (tmp_path / "output/pdf/cashpilot_treasury_report.pdf").exists()
