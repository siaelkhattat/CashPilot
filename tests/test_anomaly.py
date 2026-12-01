import pandas as pd

from cashpilot.anomaly import detect_weekly_anomalies


def artificial_weekly() -> pd.DataFrame:
    values = [100.0, 102.0, 98.0, 101.0, 99.0, 103.0] * 5
    return pd.DataFrame(
        {
            "week_ending": pd.date_range("2025-01-03", periods=len(values), freq="W-FRI"),
            "inflows": values,
            "outflows": [value * 0.9 for value in values],
            "net_cash_flow": [value * 0.1 for value in values],
        }
    )


def test_robust_flags_use_only_prior_history() -> None:
    weekly = artificial_weekly()
    baseline = detect_weekly_anomalies(weekly, window=10, minimum_history=6, threshold=4)
    changed = weekly.copy()
    changed.loc[25:, "inflows"] = 1_000_000
    changed_result = detect_weekly_anomalies(changed, window=10, minimum_history=6, threshold=4)

    before_change = baseline.loc[
        (baseline["target"] == "inflows")
        & (baseline["week_ending"] < weekly.loc[25, "week_ending"]),
        "robust_z_score",
    ].reset_index(drop=True)
    changed_before = changed_result.loc[
        (changed_result["target"] == "inflows")
        & (changed_result["week_ending"] < weekly.loc[25, "week_ending"]),
        "robust_z_score",
    ].reset_index(drop=True)
    pd.testing.assert_series_equal(before_change, changed_before)
    assert changed_result.loc[
        (changed_result["target"] == "inflows")
        & (changed_result["week_ending"] == weekly.loc[25, "week_ending"]),
        "is_unusual",
    ].item()


def test_flags_are_explicitly_not_fraud_labels() -> None:
    result = detect_weekly_anomalies(artificial_weekly(), window=10, minimum_history=6, threshold=4)
    assert not result["is_fraud_label"].any()
    assert result["review_label"].str.contains("analyst review").all()
