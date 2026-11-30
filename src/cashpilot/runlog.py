"""Durable SQLite workflow run logging."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

RUN_LOG_SCHEMA = """
CREATE TABLE IF NOT EXISTS workflow_runs (
    run_id TEXT PRIMARY KEY,
    started_at_utc TEXT NOT NULL,
    completed_at_utc TEXT,
    status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'failed')),
    current_stage TEXT NOT NULL,
    source_path TEXT NOT NULL,
    duration_seconds REAL,
    error_type TEXT,
    error_message TEXT,
    result_json TEXT
);
"""


def start_run(database: Path, run_id: str, source: Path) -> None:
    database.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database) as connection:
        connection.executescript(RUN_LOG_SCHEMA)
        connection.execute(
            """
            INSERT INTO workflow_runs (
                run_id, started_at_utc, status, current_stage, source_path
            ) VALUES (?, ?, 'running', 'initializing', ?)
            """,
            (run_id, datetime.now(timezone.utc).isoformat(), str(source.resolve())),
        )


def update_stage(database: Path, run_id: str, stage: str) -> None:
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE workflow_runs SET current_stage = ? WHERE run_id = ?",
            (stage, run_id),
        )


def finish_run(
    database: Path,
    run_id: str,
    status: str,
    stage: str,
    duration_seconds: float,
    result: dict[str, object] | None = None,
    error: Exception | None = None,
) -> None:
    if status not in {"succeeded", "failed"}:
        raise ValueError("Final run status must be succeeded or failed")
    with sqlite3.connect(database) as connection:
        connection.execute(
            """
            UPDATE workflow_runs
            SET completed_at_utc = ?, status = ?, current_stage = ?,
                duration_seconds = ?, error_type = ?, error_message = ?, result_json = ?
            WHERE run_id = ?
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                status,
                stage,
                duration_seconds,
                type(error).__name__ if error else None,
                str(error)[:2_000] if error else None,
                json.dumps(result, sort_keys=True) if result is not None else None,
                run_id,
            ),
        )
