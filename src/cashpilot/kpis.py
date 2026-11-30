"""Evidence-supported treasury KPIs and explicit unavailability reasons."""

from __future__ import annotations

import pandas as pd

UNAVAILABLE_KPIS = {
    "DSO": "No accounts receivable, credit sales, invoice dates, or settlement dates.",
    "DPO": "No accounts payable, credit purchases, supplier invoices, or settlements.",
    "DIO": "No inventory or cost of goods sold.",
    "cash_conversion_cycle": "DSO, DPO, and DIO inputs are unavailable.",
    "working_capital": "No current assets or current liabilities balance sheet.",
    "cash_runway": "Sovereign TGA flows do not support a meaningful corporate burn interpretation.",
}


def calculate_supported_kpis(
    daily: pd.DataFrame,
    weekly: pd.DataFrame,
    forecast: pd.DataFrame,
    reserve_gap: float,
) -> dict[str, object]:
    if daily.empty or weekly.empty or forecast.empty:
        raise ValueError("KPI calculation requires daily, weekly, and forecast data")
    trailing = weekly.tail(min(13, len(weekly)))
    return {
        "currency": "USD",
        "unit": "USD millions",
        "last_observed_date": pd.Timestamp(daily.iloc[-1]["record_date"]).strftime("%Y-%m-%d"),
        "last_observed_cash": float(daily.iloc[-1]["closing_cash"]),
        "trailing_13_week_average_inflows": float(trailing["inflows"].mean()),
        "trailing_13_week_average_outflows": float(trailing["outflows"].mean()),
        "trailing_13_week_average_net_flow": float(trailing["net_cash_flow"].mean()),
        "forecast_13_week_total_inflows": float(forecast["inflows"].sum()),
        "forecast_13_week_total_outflows": float(forecast["outflows"].sum()),
        "forecast_13_week_total_net_flow": float(forecast["net_cash_flow"].sum()),
        "forecast_minimum_projected_cash": float(forecast["projected_cash"].min()),
        "forecast_ending_projected_cash": float(forecast.iloc[-1]["projected_cash"]),
        "scenario_maximum_reserve_gap": float(reserve_gap),
        "unavailable": UNAVAILABLE_KPIS,
    }
