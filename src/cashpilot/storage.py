"""SQLite persistence for immutable import evidence and normalized cash facts."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS imports (
    import_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_sha256 TEXT NOT NULL UNIQUE,
    source_path TEXT NOT NULL,
    imported_at_utc TEXT NOT NULL,
    source_row_count INTEGER NOT NULL,
    normalized_row_count INTEGER NOT NULL,
    rejected_row_count INTEGER NOT NULL,
    manifest_json TEXT,
    status TEXT NOT NULL CHECK (status IN ('completed', 'failed'))
);

CREATE TABLE IF NOT EXISTS daily_cash_facts (
    record_date TEXT PRIMARY KEY,
    opening_cash REAL NOT NULL,
    inflows REAL NOT NULL CHECK (inflows >= 0),
    outflows REAL NOT NULL CHECK (outflows >= 0),
    net_cash_flow REAL NOT NULL,
    closing_cash REAL NOT NULL,
    reconciliation_difference REAL NOT NULL,
    currency TEXT NOT NULL CHECK (currency = 'USD'),
    unit TEXT NOT NULL CHECK (unit = 'USD millions'),
    is_observed INTEGER NOT NULL CHECK (is_observed = 1),
    import_id INTEGER NOT NULL REFERENCES imports(import_id)
);
"""


@dataclass(frozen=True)
class ImportReceipt:
    import_id: int
    already_imported: bool
    normalized_row_count: int
    rejected_row_count: int


def initialize_database(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def persist_import(
    database: Path,
    source_path: Path,
    source_row_count: int,
    daily_facts: pd.DataFrame,
    rejected_row_count: int,
    manifest: dict[str, object] | None = None,
) -> ImportReceipt:
    """Persist an import transactionally; identical source bytes are idempotent."""

    database.parent.mkdir(parents=True, exist_ok=True)
    source_digest = file_sha256(source_path)
    with sqlite3.connect(database) as connection:
        initialize_database(connection)
        existing = connection.execute(
            "SELECT import_id, normalized_row_count, rejected_row_count "
            "FROM imports WHERE source_sha256 = ? AND status = 'completed'",
            (source_digest,),
        ).fetchone()
        if existing:
            return ImportReceipt(existing[0], True, existing[1], existing[2])

        cursor = connection.execute(
            """
            INSERT INTO imports (
                source_sha256, source_path, imported_at_utc, source_row_count,
                normalized_row_count, rejected_row_count, manifest_json, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'completed')
            """,
            (
                source_digest,
                str(source_path.resolve()),
                datetime.now(timezone.utc).isoformat(),
                source_row_count,
                len(daily_facts),
                rejected_row_count,
                json.dumps(manifest, sort_keys=True) if manifest else None,
            ),
        )
        import_id = int(cursor.lastrowid)
        rows = [
            (
                row.record_date.strftime("%Y-%m-%d"),
                float(row.opening_cash),
                float(row.inflows),
                float(row.outflows),
                float(row.net_cash_flow),
                float(row.closing_cash),
                float(row.reconciliation_difference),
                row.currency,
                row.unit,
                int(row.is_observed),
                import_id,
            )
            for row in daily_facts.itertuples(index=False)
        ]
        connection.executemany(
            """
            INSERT INTO daily_cash_facts (
                record_date, opening_cash, inflows, outflows, net_cash_flow,
                closing_cash, reconciliation_difference, currency, unit,
                is_observed, import_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(record_date) DO UPDATE SET
                opening_cash = excluded.opening_cash,
                inflows = excluded.inflows,
                outflows = excluded.outflows,
                net_cash_flow = excluded.net_cash_flow,
                closing_cash = excluded.closing_cash,
                reconciliation_difference = excluded.reconciliation_difference,
                currency = excluded.currency,
                unit = excluded.unit,
                is_observed = excluded.is_observed,
                import_id = excluded.import_id
            """,
            rows,
        )
    return ImportReceipt(import_id, False, len(daily_facts), rejected_row_count)


def load_daily_facts(database: Path) -> pd.DataFrame:
    with sqlite3.connect(database) as connection:
        frame = pd.read_sql_query("SELECT * FROM daily_cash_facts ORDER BY record_date", connection)
    if not frame.empty:
        frame["record_date"] = pd.to_datetime(frame["record_date"])
        monetary_columns = [
            "opening_cash",
            "inflows",
            "outflows",
            "net_cash_flow",
            "closing_cash",
            "reconciliation_difference",
        ]
        frame[monetary_columns] = frame[monetary_columns].astype(float)
        frame["is_observed"] = frame["is_observed"].astype(bool)
    return frame
