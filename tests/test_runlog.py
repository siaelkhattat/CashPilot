import sqlite3
from pathlib import Path

from cashpilot.runlog import finish_run, start_run, update_stage


def test_run_log_records_failed_stage_and_error(tmp_path: Path) -> None:
    database = tmp_path / "cashpilot.sqlite"
    source = tmp_path / "artificial.csv"
    source.write_text("fixture\n", encoding="utf-8")

    start_run(database, "run-1", source)
    update_stage(database, "run-1", "validating")
    error = ValueError("invalid artificial input")
    finish_run(database, "run-1", "failed", "validating", 0.5, error=error)

    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT status, current_stage, error_type, error_message FROM workflow_runs"
        ).fetchone()
    assert row == ("failed", "validating", "ValueError", "invalid artificial input")
