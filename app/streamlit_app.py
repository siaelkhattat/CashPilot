"""CashPilot treasury dashboard."""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cashpilot.alerts import evaluate_alerts
from cashpilot.scenarios import PRESETS, ScenarioAssumptions, run_scenario
from cashpilot.storage import load_daily_facts
from cashpilot.treasury import aggregate_weekly, source_reconciliation_summary

ROOT = Path(__file__).resolve().parents[1]
DATABASE = Path(os.environ.get("CASHPILOT_DATABASE", ROOT / "data/cashpilot.sqlite"))
REPORTS_DIR = Path(os.environ.get("CASHPILOT_REPORTS_DIR", ROOT / "reports/generated"))


def money(value: float) -> str:
    return f"{value:,.0f} USDm"


@st.cache_data(show_spinner=False)
def load_artifacts(
    database: str, reports_dir: str
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, object]]:
    daily = load_daily_facts(Path(database))
    weekly = aggregate_weekly(daily)
    report_path = Path(reports_dir)
    forecast = pd.read_csv(report_path / "forecast.csv", parse_dates=["forecast_date"])
    metrics = pd.read_csv(report_path / "model_metrics.csv")
    metadata = json.loads((report_path / "model_metadata.json").read_text(encoding="utf-8"))
    return daily, weekly, forecast, metrics, metadata


def flow_chart(weekly: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=weekly["week_ending"], y=weekly["inflows"], name="Deposits", line_color="#0f766e"
        )
    )
    figure.add_trace(
        go.Scatter(
            x=weekly["week_ending"],
            y=weekly["outflows"],
            name="Withdrawals",
            line_color="#dc2626",
        )
    )
    figure.update_layout(
        title="Observed weekly cash flows",
        yaxis_title="USD millions",
        hovermode="x unified",
        legend_orientation="h",
        margin=dict(l=20, r=20, t=55, b=20),
    )
    return figure


def forecast_chart(weekly: pd.DataFrame, forecast: pd.DataFrame) -> go.Figure:
    history = weekly.tail(104)
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=history["week_ending"],
            y=history["closing_cash"],
            name="Observed closing cash",
            line_color="#334155",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=forecast["forecast_date"],
            y=forecast["projected_cash_upper"],
            line=dict(width=0),
            name="90% upper",
            showlegend=False,
        )
    )
    figure.add_trace(
        go.Scatter(
            x=forecast["forecast_date"],
            y=forecast["projected_cash_lower"],
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(59, 130, 246, 0.18)",
            name="Nominal 90% interval",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=forecast["forecast_date"],
            y=forecast["projected_cash"],
            name="Conditional forecast",
            line=dict(color="#1d4ed8", width=3),
        )
    )
    figure.update_layout(
        title="Observed and conditional cash path",
        yaxis_title="USD millions",
        hovermode="x unified",
        legend_orientation="h",
        margin=dict(l=20, r=20, t=55, b=20),
    )
    return figure


def scenario_chart(path: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=path["forecast_date"],
            y=path["closing_cash"],
            name="Modeled closing cash",
            line=dict(color="#1d4ed8", width=3),
        )
    )
    figure.add_trace(
        go.Scatter(
            x=path["forecast_date"],
            y=path["minimum_reserve"],
            name="User-entered reserve",
            line=dict(color="#dc2626", dash="dash"),
        )
    )
    figure.update_layout(
        title="Conditional scenario — not observed",
        yaxis_title="USD millions",
        hovermode="x unified",
        legend_orientation="h",
        margin=dict(l=20, r=20, t=55, b=20),
    )
    return figure


st.set_page_config(page_title="CashPilot", page_icon="💧", layout="wide")
st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; max-width: 1500px;}
    [data-testid="stMetric"] {background: #f8fafc; border: 1px solid #e2e8f0;
      border-radius: 10px; padding: 14px;}
    .cp-label {color:#64748b; font-size:.82rem; text-transform:uppercase; letter-spacing:.08em;}
    </style>
    """,
    unsafe_allow_html=True,
)

required_paths = [
    DATABASE,
    REPORTS_DIR / "forecast.csv",
    REPORTS_DIR / "model_metrics.csv",
    REPORTS_DIR / "model_metadata.json",
]
missing_paths = [path for path in required_paths if not path.exists()]
if missing_paths:
    st.error("CashPilot artifacts are missing. Run the local workflow first.")
    st.code("cashpilot-import data/raw/<downloaded-file>.csv\ncashpilot-forecast")
    st.caption("Missing: " + ", ".join(str(path) for path in missing_paths))
    st.stop()

daily, weekly, forecast, model_metrics, metadata = load_artifacts(str(DATABASE), str(REPORTS_DIR))
anomaly_path = REPORTS_DIR / "anomalies.csv"
anomalies = (
    pd.read_csv(anomaly_path, parse_dates=["week_ending"])
    if anomaly_path.exists()
    else pd.DataFrame()
)
forecast_origin = date.fromisoformat(str(metadata["forecast_origin_observed_date"]))
coverage = metadata["uncertainty"]["empirical_untouched_test_coverage"]
selected_models = metadata["selected_models_from_validation_only"]
reconciliation = source_reconciliation_summary(daily)

st.title("CashPilot")
st.caption(
    "Predictive treasury & cash-flow automation · U.S. Treasury TGA · "
    "analytical prototype, advisory only"
)

with st.sidebar:
    st.header("Scenario controls")
    preset_name = st.selectbox("Preset", list(PRESETS))
    preset = PRESETS[preset_name]
    reserve = st.number_input(
        "Minimum reserve (USDm)", min_value=0.0, value=500_000.0, step=10_000.0
    )
    inflow_change = st.slider(
        "Deposit change", -50.0, 50.0, float(preset.inflow_change_pct), 1.0, format="%.0f%%"
    )
    outflow_change = st.slider(
        "Withdrawal change", -50.0, 50.0, float(preset.outflow_change_pct), 1.0, format="%.0f%%"
    )
    delay_share = st.slider(
        "Share of deposits delayed",
        0.0,
        1.0,
        float(preset.delayed_inflow_share),
        0.05,
        format="%.0f%%",
    )
    delay_weeks = st.slider("Delay (weeks)", 0, 6, int(preset.inflow_delay_weeks), 1)
    financing_inflow = st.number_input(
        "Financing inflow in week 1 (USDm)", min_value=0.0, value=0.0, step=10_000.0
    )
    financing_outflow = st.number_input(
        "Financing repayment in week 13 (USDm)", min_value=0.0, value=0.0, step=10_000.0
    )
    st.caption("All controls are explicit modeled assumptions, never actual transactions.")

assumptions = ScenarioAssumptions(
    name=preset_name,
    inflow_change_pct=inflow_change,
    outflow_change_pct=outflow_change,
    delayed_inflow_share=delay_share,
    inflow_delay_weeks=delay_weeks,
    financing_inflows={1: financing_inflow} if financing_inflow else {},
    financing_outflows={len(forecast): financing_outflow} if financing_outflow else {},
)
scenario = run_scenario(
    forecast,
    starting_cash=float(daily.iloc[-1]["closing_cash"]),
    minimum_reserve=reserve,
    assumptions=assumptions,
)
alerts = evaluate_alerts(
    scenario,
    forecast_origin=forecast_origin,
    as_of_date=date.today(),
    empirical_coverage={key: float(value) for key, value in coverage.items()},
    nominal_coverage=float(metadata["config"]["interval_level"]),
)

overview, quality, history, forecast_tab, scenarios, limitations = st.tabs(
    [
        "Executive overview",
        "Data quality",
        "History",
        "Forecast & models",
        "Scenarios & alerts",
        "Limitations",
    ]
)

with overview:
    columns = st.columns(4)
    columns[0].metric("Last observed cash", money(float(daily.iloc[-1]["closing_cash"])))
    columns[1].metric("Last weekly net flow", money(float(weekly.iloc[-1]["net_cash_flow"])))
    columns[2].metric("13-week modeled minimum", money(scenario.minimum_cash))
    columns[3].metric("Modeled reserve gap", money(scenario.maximum_reserve_gap))
    st.plotly_chart(
        forecast_chart(weekly, forecast), width="stretch", key="overview_forecast_chart"
    )
    st.info(
        "Projected cash is conditional on selected flow forecasts and scenario inputs. "
        "Only the dark historical series is observed."
    )
    info_columns = st.columns(4)
    info_columns[0].caption("Dataset")
    info_columns[0].write("Daily Treasury Statement — TGA")
    info_columns[1].caption("Observed period")
    info_columns[1].write(
        f"{daily.iloc[0]['record_date']:%Y-%m-%d} → {daily.iloc[-1]['record_date']:%Y-%m-%d}"
    )
    info_columns[2].caption("Forecast origin")
    info_columns[2].write(f"{forecast_origin.isoformat()} · 13 weeks")
    info_columns[3].caption("Currency / last run")
    info_columns[3].write(
        f"USD millions · {str(metadata['generated_at_utc'])[:19].replace('T', ' ')} UTC"
    )

with quality:
    columns = st.columns(5)
    columns[0].metric("Daily facts", f"{len(daily):,}")
    columns[1].metric("Weekly facts", f"{len(weekly):,}")
    columns[2].metric("Exact reconciliations", f"{reconciliation['exact_reconciliation_count']:,}")
    columns[3].metric("Max daily difference", money(reconciliation["maximum_absolute_difference"]))
    columns[4].metric("Continuity breaks", f"{reconciliation['continuity_break_count']:,}")
    st.write(
        "All daily observations reconcile within the publisher's ±USD 1 million rounding "
        "tolerance. Missing reporting days are not filled with zero."
    )
    st.dataframe(
        weekly[["week_ending", "reporting_days", "balance_reconciliation_difference"]].tail(20),
        width="stretch",
        hide_index=True,
    )

with history:
    st.plotly_chart(flow_chart(weekly), width="stretch", key="history_flow_chart")
    net_figure = go.Figure(
        go.Bar(
            x=weekly["week_ending"],
            y=weekly["net_cash_flow"],
            marker_color=[
                "#0f766e" if value >= 0 else "#dc2626" for value in weekly["net_cash_flow"]
            ],
        )
    )
    net_figure.update_layout(
        title="Observed weekly net cash flow",
        yaxis_title="USD millions",
        margin=dict(l=20, r=20, t=55, b=20),
    )
    st.plotly_chart(net_figure, width="stretch", key="history_net_chart")
    st.subheader("Unusual magnitude review")
    if anomalies.empty:
        st.caption("Run `cashpilot-anomalies` or `cashpilot-run` to refresh anomaly review.")
    else:
        flagged = anomalies.loc[anomalies["is_unusual"]].sort_values("week_ending", ascending=False)
        st.write(
            f"{len(flagged)} target-weeks exceed the backward-looking robust threshold. "
            "These are review flags, not fraud labels."
        )
        st.dataframe(
            flagged[
                [
                    "week_ending",
                    "target",
                    "observed_value",
                    "prior_rolling_median",
                    "robust_z_score",
                    "review_label",
                ]
            ],
            width="stretch",
            hide_index=True,
        )

with forecast_tab:
    st.plotly_chart(forecast_chart(weekly, forecast), width="stretch", key="models_forecast_chart")
    st.subheader("Model selection")
    st.write(
        f"Deposits: `{selected_models['inflows']}` · Withdrawals: "
        f"`{selected_models['outflows']}` · selected on rolling validation only."
    )
    overall = model_metrics.loc[model_metrics["horizon_week"].eq(0)].copy()
    overall["wape"] = overall["wape"].map(lambda value: f"{value:.2%}")
    st.dataframe(
        overall[["split", "target", "model", "observation_count", "mae", "rmse", "wape", "bias"]],
        width="stretch",
        hide_index=True,
    )
    st.warning(
        f"Nominal 90% interval coverage on the untouched test: deposits "
        f"{float(coverage['inflows']):.1%}, withdrawals {float(coverage['outflows']):.1%}. "
        "Bands are under-calibrated and should not be treated as guarantees."
    )

with scenarios:
    columns = st.columns(4)
    columns[0].metric("Modeled minimum cash", money(scenario.minimum_cash))
    columns[1].metric(
        "First reserve breach",
        "None"
        if scenario.first_reserve_breach is None
        else scenario.first_reserve_breach.strftime("%Y-%m-%d"),
    )
    columns[2].metric("Maximum reserve gap", money(scenario.maximum_reserve_gap))
    columns[3].metric("Funding gap to zero", money(scenario.maximum_funding_gap))
    st.plotly_chart(scenario_chart(scenario.path), width="stretch", key="scenario_cash_chart")
    if scenario.deferred_inflows_beyond_horizon:
        st.info(
            f"{money(scenario.deferred_inflows_beyond_horizon)} of modeled deposits are "
            "shifted beyond the 13-week horizon and are not counted inside it."
        )
    st.subheader("Advisory alerts")
    if not alerts:
        st.success("No scenario or freshness alerts at the selected thresholds.")
    for alert in alerts:
        label = f"{alert.title}: {alert.message}"
        if alert.severity == "critical":
            st.error(label)
        elif alert.severity == "warning":
            st.warning(label)
        else:
            st.info(label)
    st.dataframe(scenario.path, width="stretch", hide_index=True)

with limitations:
    st.subheader("What CashPilot does not claim")
    st.markdown(
        """
        - This is U.S. sovereign treasury data, not a corporate bank account.
        - Deposits and withdrawals are cash movements, not revenue and expenses.
        - DSO, DPO, DIO, cash conversion cycle and working capital are unavailable
          because invoices, receivables, payables, inventory and credit sales are absent.
        - Scenario reserves, delays and financing are user-entered assumptions.
        - Alerts are advisory and never initiate payments or financial instructions.
        - Forecast intervals under-covered on the 13-week test and are not guaranteed.
        """
    )
    st.caption(
        "Source values are rounded to USD millions. Read docs/DATASET.md, "
        "docs/METHODOLOGY.md and docs/FORECASTING.md for provenance and methods."
    )
