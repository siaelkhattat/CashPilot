import pandas as pd

from cashpilot.treasury import aggregate_weekly, continuity_breaks


def artificial_daily_facts() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "record_date": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-08"]),
            "opening_cash": [100.0, 115.0, 108.0],
            "inflows": [25.0, 3.0, 10.0],
            "outflows": [10.0, 10.0, 3.0],
            "net_cash_flow": [15.0, -7.0, 7.0],
            "closing_cash": [115.0, 108.0, 115.0],
        }
    )


def test_weekly_financial_identities() -> None:
    weekly = aggregate_weekly(artificial_daily_facts())

    assert len(weekly) == 2
    assert weekly.iloc[0]["inflows"] == 28
    assert weekly.iloc[0]["outflows"] == 20
    assert weekly.iloc[0]["net_cash_flow"] == 8
    assert weekly.iloc[0]["closing_cash"] == 108
    assert weekly.iloc[0]["flow_identity_difference"] == 0
    assert weekly.iloc[0]["balance_reconciliation_difference"] == 0


def test_continuity_uses_prior_observed_closing_across_calendar_gap() -> None:
    assert continuity_breaks(artificial_daily_facts()).empty

    broken = artificial_daily_facts()
    broken.loc[2, "opening_cash"] = 109
    result = continuity_breaks(broken)
    assert result.iloc[0]["continuity_difference"] == 1
