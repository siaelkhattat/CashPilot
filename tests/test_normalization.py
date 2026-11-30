"""Normalization tests use explicitly artificial DTS-like source rows."""

import pandas as pd

from cashpilot.normalization import normalize_daily_tga


def artificial_day(
    record_date: str = "2024-01-02",
    opening: float = 100,
    inflows: float = 25,
    outflows: float = 10,
    closing: float = 115,
) -> pd.DataFrame:
    values = {
        "Treasury General Account (TGA) Opening Balance": opening,
        "Total TGA Deposits (Table II)": inflows,
        "Total TGA Withdrawals (Table II) (-)": outflows,
        "Treasury General Account (TGA) Closing Balance": closing,
    }
    return pd.DataFrame(
        [
            {
                "record_date": record_date,
                "account_type": account_type,
                "open_today_bal": str(value),
            }
            for account_type, value in values.items()
        ]
    )


def test_normalizes_cash_identity_and_preserves_observed_closing() -> None:
    result = normalize_daily_tga(artificial_day(closing=116))

    assert result.rejected.empty
    row = result.daily_facts.iloc[0]
    assert row["net_cash_flow"] == 15
    assert row["closing_cash"] == 116
    assert row["reconciliation_difference"] == 1
    assert row["currency"] == "USD"
    assert row["is_observed"]


def test_rejects_date_outside_rounding_tolerance() -> None:
    result = normalize_daily_tga(artificial_day(closing=117))

    assert result.daily_facts.empty
    assert len(result.rejected) == 4
    assert result.rejected["rejection_reason"].str.contains("reconciliation").all()


def test_rejects_incomplete_date_instead_of_filling_zero() -> None:
    source = artificial_day().iloc[:3]

    result = normalize_daily_tga(source)

    assert result.daily_facts.empty
    assert len(result.rejected) == 3
    assert result.rejected["rejection_reason"].str.contains("incomplete").all()


def test_rejects_negative_flow_magnitude_for_review() -> None:
    result = normalize_daily_tga(artificial_day(inflows=-1, closing=89))

    assert result.daily_facts.empty
    assert result.rejected["rejection_reason"].str.contains("negative").all()
