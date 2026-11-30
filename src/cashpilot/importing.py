"""Validate, normalize, persist, aggregate, and inspect one DTS acquisition."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from cashpilot.eda import build_eda_summary, write_eda_summary
from cashpilot.normalization import normalize_daily_tga
from cashpilot.storage import load_daily_facts, persist_import
from cashpilot.treasury import aggregate_weekly, source_reconciliation_summary
from cashpilot.validation import validate_dts_rows
from cashpilot.visualization import write_history_svg


def find_manifest(source: Path) -> dict[str, object] | None:
    candidate = source.with_suffix(".manifest.json")
    if candidate.exists():
        return json.loads(candidate.read_text(encoding="utf-8"))
    return None


def run_import(
    source: Path,
    database: Path,
    quarantine: Path,
    processed_dir: Path,
    reports_dir: Path,
) -> dict[str, object]:
    raw = pd.read_csv(source, dtype="string", keep_default_na=False)
    validation = validate_dts_rows(raw)
    if not validation.rejected.empty:
        quarantine.parent.mkdir(parents=True, exist_ok=True)
        validation.rejected.to_csv(quarantine, index=False)
        raise ValueError(
            f"Source validation failed: {len(validation.rejected)} rows quarantined at {quarantine}"
        )

    normalized = normalize_daily_tga(validation.valid)
    if not normalized.rejected.empty:
        quarantine.parent.mkdir(parents=True, exist_ok=True)
        normalized.rejected.to_csv(quarantine, index=False)
    if normalized.daily_facts.empty:
        raise ValueError("No complete reconciled daily TGA observations were available")

    receipt = persist_import(
        database,
        source,
        len(raw),
        normalized.daily_facts,
        len(normalized.rejected),
        find_manifest(source),
    )
    daily = load_daily_facts(database)
    weekly = aggregate_weekly(daily)
    processed_dir.mkdir(parents=True, exist_ok=True)
    daily.to_csv(processed_dir / "daily_cash_facts.csv", index=False)
    weekly.to_csv(processed_dir / "weekly_cash_facts.csv", index=False)
    summary = build_eda_summary(daily, weekly)
    write_eda_summary(summary, reports_dir / "eda_summary.json")
    write_history_svg(weekly, reports_dir / "history.svg")
    return {
        "import_id": receipt.import_id,
        "already_imported": receipt.already_imported,
        "source_rows": len(raw),
        "daily_rows": len(daily),
        "weekly_rows": len(weekly),
        "normalization_rejected_rows": len(normalized.rejected),
        "reconciliation": source_reconciliation_summary(daily),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--database", type=Path, default=Path("data/cashpilot.sqlite"))
    parser.add_argument(
        "--quarantine", type=Path, default=Path("data/quarantine/rejected_rows.csv")
    )
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--reports-dir", type=Path, default=Path("reports/generated"))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_import(
        args.source,
        args.database,
        args.quarantine,
        args.processed_dir,
        args.reports_dir,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
