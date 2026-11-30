"""Normalize validated DTS source lines into daily treasury facts."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

ACCOUNT_TYPE_MAP = {
    "Treasury General Account (TGA) Opening Balance": "opening_cash",
    "Total TGA Deposits (Table II)": "inflows",
    "Total TGA Withdrawals (Table II) (-)": "outflows",
    "Treasury General Account (TGA) Closing Balance": "closing_cash",
}
NORMALIZED_VALUE_COLUMNS = list(ACCOUNT_TYPE_MAP.values())
RECONCILIATION_TOLERANCE_USD_MILLIONS = 1.0


@dataclass(frozen=True)
class NormalizationResult:
    """Normalized daily facts and source rows excluded with reasons."""

    daily_facts: pd.DataFrame
    rejected: pd.DataFrame


def _reject_rows(source: pd.DataFrame, dates: set[str], reason: str) -> pd.DataFrame:
    rejected = source.loc[source["record_date"].astype(str).isin(dates)].copy()
    rejected["rejection_reason"] = reason
    return rejected


def normalize_daily_tga(source: pd.DataFrame) -> NormalizationResult:
    """Build one daily fact per complete, reconciled post-2022 TGA reporting date.

    The source places each daily value in ``open_today_bal`` after its April 2022
    structure change. Earlier rows are retained in raw storage but are not silently
    mapped across a reporting regime change.
    """

    selected = source.loc[source["account_type"].isin(ACCOUNT_TYPE_MAP)].copy()
    selected["metric"] = selected["account_type"].map(ACCOUNT_TYPE_MAP)
    selected["value"] = pd.to_numeric(selected["open_today_bal"], errors="coerce")

    rejection_frames: list[pd.DataFrame] = []
    invalid_numeric_dates = set(selected.loc[selected["value"].isna(), "record_date"].astype(str))
    if invalid_numeric_dates:
        rejection_frames.append(
            _reject_rows(selected, invalid_numeric_dates, "invalid normalized monetary value")
        )
        selected = selected.loc[~selected["record_date"].astype(str).isin(invalid_numeric_dates)]

    counts = selected.groupby(["record_date", "metric"]).size().unstack(fill_value=0)
    counts = counts.reindex(columns=NORMALIZED_VALUE_COLUMNS, fill_value=0)
    incomplete_dates = set(counts.index[(counts != 1).any(axis=1)].astype(str))
    if incomplete_dates:
        rejection_frames.append(
            _reject_rows(selected, incomplete_dates, "incomplete or duplicate daily TGA metrics")
        )
        selected = selected.loc[~selected["record_date"].astype(str).isin(incomplete_dates)]

    if selected.empty:
        empty = pd.DataFrame(
            columns=[
                "record_date",
                *NORMALIZED_VALUE_COLUMNS,
                "net_cash_flow",
                "reconciliation_difference",
                "currency",
                "unit",
                "is_observed",
            ]
        )
        rejected = pd.concat(rejection_frames, ignore_index=True) if rejection_frames else selected
        return NormalizationResult(empty, rejected)

    facts = (
        selected.pivot(index="record_date", columns="metric", values="value")
        .reset_index()
        .rename_axis(columns=None)
    )
    facts["record_date"] = pd.to_datetime(facts["record_date"], format="%Y-%m-%d")
    facts = facts.sort_values("record_date").reset_index(drop=True)

    negative_mask = (facts[["inflows", "outflows"]] < 0).any(axis=1)
    negative_dates = set(facts.loc[negative_mask, "record_date"].dt.strftime("%Y-%m-%d"))
    if negative_dates:
        rejection_frames.append(
            _reject_rows(
                selected, negative_dates, "negative total cash-flow magnitude requires review"
            )
        )
        facts = facts.loc[~negative_mask].copy()

    facts["net_cash_flow"] = facts["inflows"] - facts["outflows"]
    facts["reconciliation_difference"] = (
        facts["closing_cash"] - facts["opening_cash"] - facts["net_cash_flow"]
    )
    outside_tolerance = (
        facts["reconciliation_difference"].abs() > RECONCILIATION_TOLERANCE_USD_MILLIONS
    )
    unreconciled_dates = set(facts.loc[outside_tolerance, "record_date"].dt.strftime("%Y-%m-%d"))
    if unreconciled_dates:
        rejection_frames.append(
            _reject_rows(
                selected, unreconciled_dates, "daily balance reconciliation exceeds tolerance"
            )
        )
        facts = facts.loc[~outside_tolerance].copy()

    facts["currency"] = "USD"
    facts["unit"] = "USD millions"
    facts["is_observed"] = True
    rejected = (
        pd.concat(rejection_frames, ignore_index=True)
        if rejection_frames
        else pd.DataFrame(columns=[*selected.columns, "rejection_reason"])
    )
    return NormalizationResult(facts.reset_index(drop=True), rejected)
