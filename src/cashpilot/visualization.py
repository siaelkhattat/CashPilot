"""Dependency-light historical charts for reproducible pipeline artifacts."""

# ruff: noqa: E501 -- SVG markup remains readable as one element per source line.

from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd


def _points(values: pd.Series, x0: float, y0: float, width: float, height: float) -> str:
    minimum = float(values.min())
    maximum = float(values.max())
    span = maximum - minimum or 1.0
    x_step = width / max(len(values) - 1, 1)
    return " ".join(
        f"{x0 + index * x_step:.1f},{y0 + height - (float(value) - minimum) / span * height:.1f}"
        for index, value in enumerate(values)
    )


def write_history_svg(weekly: pd.DataFrame, output: Path) -> None:
    """Write a two-panel SVG of observed weekly flows and closing balance."""

    if weekly.empty:
        raise ValueError("Cannot plot an empty weekly series")
    ordered = weekly.sort_values("week_ending")
    start = escape(str(ordered.iloc[0]["period_start"])[:10])
    end = escape(str(ordered.iloc[-1]["period_end"])[:10])
    inflow_points = _points(ordered["inflows"], 70, 75, 1040, 210)
    outflow_points = _points(ordered["outflows"], 70, 75, 1040, 210)
    balance_points = _points(ordered["closing_cash"], 70, 365, 1040, 210)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="650" viewBox="0 0 1200 650">
<rect width="1200" height="650" fill="#f7fafc"/>
<text x="70" y="34" font-family="sans-serif" font-size="24" fill="#172554">Observed weekly TGA cash history</text>
<text x="70" y="56" font-family="sans-serif" font-size="13" fill="#475569">{start} to {end} · USD millions · reporting days only</text>
<text x="70" y="70" font-family="sans-serif" font-size="14" fill="#334155">Weekly deposits and withdrawals</text>
<rect x="70" y="75" width="1040" height="210" fill="white" stroke="#cbd5e1"/>
<polyline points="{inflow_points}" fill="none" stroke="#0f766e" stroke-width="2"/>
<polyline points="{outflow_points}" fill="none" stroke="#dc2626" stroke-width="2" opacity="0.85"/>
<line x1="70" y1="310" x2="100" y2="310" stroke="#0f766e" stroke-width="3"/><text x="108" y="315" font-family="sans-serif" font-size="13">Deposits</text>
<line x1="200" y1="310" x2="230" y2="310" stroke="#dc2626" stroke-width="3"/><text x="238" y="315" font-family="sans-serif" font-size="13">Withdrawals</text>
<text x="70" y="360" font-family="sans-serif" font-size="14" fill="#334155">Observed Friday-ending closing balance</text>
<rect x="70" y="365" width="1040" height="210" fill="white" stroke="#cbd5e1"/>
<polyline points="{balance_points}" fill="none" stroke="#1d4ed8" stroke-width="2"/>
<text x="70" y="610" font-family="sans-serif" font-size="12" fill="#64748b">Source: U.S. Treasury Fiscal Data. Values are rounded to USD millions; no missing dates were filled.</text>
</svg>
"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8")
