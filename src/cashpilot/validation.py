"""Validate raw Daily Treasury Statement rows without inventing financial values."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = {
    "record_date",
    "account_type",
    "close_today_bal",
    "open_today_bal",
    "table_nbr",
    "src_line_nbr",
}
NUMERIC_COLUMNS = {
    "close_today_bal",
    "open_today_bal",
    "open_month_bal",
    "open_fiscal_year_bal",
}
NULL_STRINGS = {"", "null", "none", "nan"}


@dataclass(frozen=True)
class ValidationResult:
    """Validated and quarantined rows plus summary facts."""

    valid: pd.DataFrame
    rejected: pd.DataFrame
    duplicate_count: int

    @property
    def is_valid(self) -> bool:
        return self.rejected.empty and self.duplicate_count == 0


def _append_reason(reasons: pd.Series, mask: pd.Series, reason: str) -> pd.Series:
    updated = reasons.copy()
    updated.loc[mask] = updated.loc[mask].map(
        lambda current: f"{current}; {reason}" if current else reason
    )
    return updated


def validate_dts_rows(frame: pd.DataFrame) -> ValidationResult:
    """Validate source schema, dates, numeric values, and natural-key uniqueness."""

    missing_columns = REQUIRED_COLUMNS - set(frame.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Missing required source columns: {missing}")

    working = frame.copy()
    reasons = pd.Series("", index=working.index, dtype="string")

    blank_account = working["account_type"].isna() | working["account_type"].astype(
        str
    ).str.strip().eq("")
    reasons = _append_reason(reasons, blank_account, "missing account_type")

    parsed_dates = pd.to_datetime(working["record_date"], format="%Y-%m-%d", errors="coerce")
    reasons = _append_reason(reasons, parsed_dates.isna(), "invalid record_date")

    line_numbers = pd.to_numeric(working["src_line_nbr"], errors="coerce")
    reasons = _append_reason(reasons, line_numbers.isna(), "invalid src_line_nbr")

    for column in sorted(NUMERIC_COLUMNS & set(working.columns)):
        text = working[column].astype("string").str.strip()
        present = ~(working[column].isna() | text.str.lower().isin(NULL_STRINGS))
        parsed = pd.to_numeric(text.where(present), errors="coerce")
        reasons = _append_reason(reasons, present & parsed.isna(), f"invalid numeric {column}")

    key_columns = ["record_date", "account_type"]
    duplicate_mask = working.duplicated(key_columns, keep=False)
    reasons = _append_reason(reasons, duplicate_mask, "duplicate record_date/account_type")

    working["rejection_reason"] = reasons
    rejected = working.loc[reasons.ne("")].copy()
    valid = working.loc[reasons.eq("")].drop(columns="rejection_reason").copy()
    return ValidationResult(
        valid=valid, rejected=rejected, duplicate_count=int(duplicate_mask.sum())
    )


def validate_file(source: Path, quarantine: Path | None = None) -> ValidationResult:
    frame = pd.read_csv(source, dtype="string", keep_default_na=False)
    result = validate_dts_rows(frame)
    if quarantine is not None and not result.rejected.empty:
        quarantine.parent.mkdir(parents=True, exist_ok=True)
        result.rejected.to_csv(quarantine, index=False)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--quarantine", type=Path)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = validate_file(args.source, args.quarantine)
    print(f"Valid rows: {len(result.valid):,}")
    print(f"Rejected rows: {len(result.rejected):,}")
    if not result.is_valid:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
