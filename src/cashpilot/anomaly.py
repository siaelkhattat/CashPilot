"""Backward-looking robust anomaly flags for analyst review, never fraud labels."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from cashpilot.storage import load_daily_facts
from cashpilot.treasury import aggregate_weekly

ANOMALY_TARGETS = ("inflows", "outflows", "net_cash_flow")


def _rolling_mad(values: np.ndarray) -> float:
    median = float(np.median(values))
    return float(np.median(np.abs(values - median)))


def detect_weekly_anomalies(
    weekly: pd.DataFrame,
    window: int = 26,
    minimum_history: int = 13,
    threshold: float = 4.0,
) -> pd.DataFrame:
    """Score each target against prior observations only using median/MAD.

    A score is unavailable until ``minimum_history`` prior observations exist or when
    prior MAD is zero. Flags are unusual magnitudes for review and have no fraud meaning.
    """

    if window < minimum_history or minimum_history < 2:
        raise ValueError("Require window >= minimum_history >= 2")
    if threshold <= 0:
        raise ValueError("Threshold must be positive")
    required = {"week_ending", *ANOMALY_TARGETS}
    missing = required - set(weekly.columns)
    if missing:
        raise ValueError(f"Missing weekly columns: {', '.join(sorted(missing))}")

    rows: list[pd.DataFrame] = []
    ordered = weekly.sort_values("week_ending").reset_index(drop=True)
    for target in ANOMALY_TARGETS:
        values = ordered[target].astype(float)
        history = values.shift(1)
        center = history.rolling(window=window, min_periods=minimum_history).median()
        mad = history.rolling(window=window, min_periods=minimum_history).apply(
            _rolling_mad, raw=True
        )
        score = 0.6745 * (values - center) / mad.replace(0, np.nan)
        rows.append(
            pd.DataFrame(
                {
                    "week_ending": ordered["week_ending"],
                    "target": target,
                    "observed_value": values,
                    "prior_rolling_median": center,
                    "prior_rolling_mad": mad,
                    "robust_z_score": score,
                    "is_unusual": score.abs().ge(threshold),
                    "threshold": threshold,
                    "history_window_weeks": window,
                    "minimum_history_weeks": minimum_history,
                    "review_label": "unusual magnitude - analyst review",
                    "is_fraud_label": False,
                }
            )
        )
    return pd.concat(rows, ignore_index=True).sort_values(
        ["week_ending", "target"], ignore_index=True
    )


def run_anomaly_review(
    database: Path,
    output: Path,
    window: int = 26,
    minimum_history: int = 13,
    threshold: float = 4.0,
) -> dict[str, object]:
    weekly = aggregate_weekly(load_daily_facts(database))
    result = detect_weekly_anomalies(weekly, window, minimum_history, threshold)
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False)
    flagged = result.loc[result["is_unusual"]]
    return {
        "scored_rows": int(result["robust_z_score"].notna().sum()),
        "flagged_rows": len(flagged),
        "flagged_by_target": {
            str(key): int(value)
            for key, value in flagged.groupby("target").size().to_dict().items()
        },
        "threshold": threshold,
        "method": "backward-looking rolling median/MAD",
        "fraud_claim": False,
        "output": str(output),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("data/cashpilot.sqlite"))
    parser.add_argument("--output", type=Path, default=Path("reports/generated/anomalies.csv"))
    parser.add_argument("--window", type=int, default=26)
    parser.add_argument("--minimum-history", type=int, default=13)
    parser.add_argument("--threshold", type=float, default=4.0)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_anomaly_review(
        args.database, args.output, args.window, args.minimum_history, args.threshold
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
