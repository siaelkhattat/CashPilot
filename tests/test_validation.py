"""Validation tests use small, explicitly artificial fixtures."""

import pandas as pd
import pytest

from cashpilot.validation import validate_dts_rows


def artificial_source_rows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "record_date": "2024-01-02",
                "account_type": "Treasury General Account (TGA) Opening Balance",
                "close_today_bal": "null",
                "open_today_bal": "100",
                "open_month_bal": "100",
                "open_fiscal_year_bal": "100",
                "table_nbr": "I",
                "src_line_nbr": "1",
            },
            {
                "record_date": "2024-01-02",
                "account_type": "Total TGA Deposits (Table II)",
                "close_today_bal": "null",
                "open_today_bal": "25",
                "open_month_bal": "25",
                "open_fiscal_year_bal": "25",
                "table_nbr": "I",
                "src_line_nbr": "2",
            },
        ]
    )


def test_valid_fixture_passes_without_mutating_values() -> None:
    source = artificial_source_rows()

    result = validate_dts_rows(source)

    assert result.is_valid
    assert result.rejected.empty
    pd.testing.assert_frame_equal(result.valid.reset_index(drop=True), source)


def test_invalid_values_are_quarantined_with_all_reasons() -> None:
    source = artificial_source_rows()
    source.loc[1, "record_date"] = "not-a-date"
    source.loc[1, "open_today_bal"] = "unknown"

    result = validate_dts_rows(source)

    assert not result.is_valid
    assert len(result.valid) == 1
    assert "invalid record_date" in result.rejected.iloc[0]["rejection_reason"]
    assert "invalid numeric open_today_bal" in result.rejected.iloc[0]["rejection_reason"]


def test_duplicate_natural_keys_are_rejected() -> None:
    source = pd.concat([artificial_source_rows(), artificial_source_rows().iloc[[0]]])

    result = validate_dts_rows(source)

    assert result.duplicate_count == 2
    assert len(result.rejected) == 2


def test_missing_required_column_fails_fast() -> None:
    source = artificial_source_rows().drop(columns="account_type")

    with pytest.raises(ValueError, match="account_type"):
        validate_dts_rows(source)
