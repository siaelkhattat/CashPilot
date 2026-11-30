import sqlite3
from pathlib import Path

import pandas as pd

from cashpilot.normalization import normalize_daily_tga
from cashpilot.storage import load_daily_facts, persist_import
from tests.test_normalization import artificial_day


def test_import_is_idempotent_by_source_hash(tmp_path: Path) -> None:
    source = tmp_path / "artificial_source.csv"
    source.write_text("fixture,explicitly artificial\n", encoding="utf-8")
    facts = normalize_daily_tga(artificial_day()).daily_facts
    database = tmp_path / "cashpilot.sqlite"

    first = persist_import(database, source, 4, facts, 0)
    second = persist_import(database, source, 4, facts, 0)

    assert not first.already_imported
    assert second.already_imported
    assert first.import_id == second.import_id
    assert len(load_daily_facts(database)) == 1
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM imports").fetchone()[0] == 1


def test_nullable_integer_values_round_trip_as_sqlite_real(tmp_path: Path) -> None:
    source = tmp_path / "artificial_source.csv"
    source.write_text("fixture,explicitly artificial\n", encoding="utf-8")
    facts = normalize_daily_tga(artificial_day()).daily_facts
    for column in [
        "opening_cash",
        "inflows",
        "outflows",
        "closing_cash",
        "net_cash_flow",
        "reconciliation_difference",
    ]:
        facts[column] = facts[column].astype("Int64")
    database = tmp_path / "cashpilot.sqlite"

    persist_import(database, source, 4, facts, 0)
    loaded = load_daily_facts(database)

    assert pd.api.types.is_float_dtype(loaded["inflows"])
    assert loaded.iloc[0]["net_cash_flow"] == 15.0
    with sqlite3.connect(database) as connection:
        storage_type = connection.execute(
            "SELECT typeof(inflows) FROM daily_cash_facts"
        ).fetchone()[0]
    assert storage_type == "real"
