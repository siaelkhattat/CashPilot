"""Generate local Excel and polished PDF treasury reports."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from pypdf import PdfReader
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from cashpilot.alerts import Alert


@dataclass(frozen=True)
class ReportPaths:
    excel: Path
    pdf: Path


def _format_excel_sheet(worksheet) -> None:
    header_fill = PatternFill("solid", fgColor="1D4ED8")
    for cell in worksheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    for column_cells in worksheet.columns:
        max_length = max(len(str(cell.value or "")) for cell in column_cells)
        worksheet.column_dimensions[column_cells[0].column_letter].width = min(
            max(max_length + 2, 12), 42
        )


def write_excel_report(
    output: Path,
    daily: pd.DataFrame,
    weekly: pd.DataFrame,
    forecast: pd.DataFrame,
    metrics: pd.DataFrame,
    kpis: dict[str, object],
    alerts: list[Alert],
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    available_kpis = [
        {"KPI": key.replace("_", " ").title(), "Value": value}
        for key, value in kpis.items()
        if key not in {"unavailable"}
    ]
    unavailable = [
        {"KPI": key, "Status": "Unavailable", "Reason": reason}
        for key, reason in dict(kpis["unavailable"]).items()
    ]
    alert_rows = [
        {
            "Severity": alert.severity,
            "Code": alert.code,
            "Title": alert.title,
            "Message": alert.message,
            "Effective date": alert.effective_date,
            "Advisory only": alert.advisory_only,
        }
        for alert in alerts
    ] or [{"Severity": "none", "Code": "NONE", "Title": "No active alerts"}]

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame(available_kpis).to_excel(writer, sheet_name="Executive Summary", index=False)
        forecast.to_excel(writer, sheet_name="Forecast", index=False)
        metrics.to_excel(writer, sheet_name="Model Metrics", index=False)
        pd.DataFrame(alert_rows).to_excel(writer, sheet_name="Advisory Alerts", index=False)
        weekly.to_excel(writer, sheet_name="Weekly Cash", index=False)
        daily.to_excel(writer, sheet_name="Daily Cash", index=False)
        pd.DataFrame(unavailable).to_excel(writer, sheet_name="Unavailable KPIs", index=False)
        for worksheet in writer.book.worksheets:
            _format_excel_sheet(worksheet)


def _cash_chart(forecast: pd.DataFrame) -> Drawing:
    drawing = Drawing(470, 190)
    chart = LinePlot()
    chart.x = 45
    chart.y = 35
    chart.height = 125
    chart.width = 395
    chart.data = [
        [(index + 1, float(value)) for index, value in enumerate(forecast[column])]
        for column in ("projected_cash_lower", "projected_cash", "projected_cash_upper")
    ]
    chart.lines[0].strokeColor = colors.HexColor("#93C5FD")
    chart.lines[1].strokeColor = colors.HexColor("#1D4ED8")
    chart.lines[1].strokeWidth = 2
    chart.lines[2].strokeColor = colors.HexColor("#93C5FD")
    chart.xValueAxis.valueMin = 1
    chart.xValueAxis.valueMax = len(forecast)
    chart.xValueAxis.valueStep = 2
    chart.yValueAxis.labelTextFormat = "%.0f"
    drawing.add(chart)
    drawing.add(String(210, 8, "Forecast week", fontName="Helvetica", fontSize=8))
    drawing.add(String(45, 172, "USD millions", fontName="Helvetica", fontSize=8))
    return drawing


def _page_header_footer(canvas, document) -> None:
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
    canvas.line(18 * mm, height - 15 * mm, width - 18 * mm, height - 15 * mm)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(colors.HexColor("#1D4ED8"))
    canvas.drawString(18 * mm, height - 11 * mm, "CASHPILOT | TREASURY ANALYTICS")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawRightString(width - 18 * mm, 10 * mm, f"Page {document.page}")
    canvas.restoreState()


def write_pdf_report(
    output: Path,
    forecast: pd.DataFrame,
    metrics: pd.DataFrame,
    kpis: dict[str, object],
    alerts: list[Alert],
    run_id: str,
    forecast_origin: str,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=30,
            textColor=colors.HexColor("#172554"),
            alignment=TA_LEFT,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Section",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=colors.HexColor("#1D4ED8"),
            spaceBefore=12,
            spaceAfter=7,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Small",
            parent=styles["BodyText"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#475569"),
        )
    )
    document = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=22 * mm,
        bottomMargin=18 * mm,
        title="CashPilot Treasury Analytics Report",
        author="CashPilot",
    )
    story = [
        Paragraph("CashPilot Treasury Report", styles["ReportTitle"]),
        Paragraph(
            "Observed U.S. Treasury TGA history and conditional 13-week forecast",
            styles["Heading3"],
        ),
        Spacer(1, 5 * mm),
    ]
    summary_data = [
        ["Last observed cash", f"{float(kpis['last_observed_cash']):,.0f} USDm"],
        ["Forecast minimum cash", f"{float(kpis['forecast_minimum_projected_cash']):,.0f} USDm"],
        ["Forecast ending cash", f"{float(kpis['forecast_ending_projected_cash']):,.0f} USDm"],
        ["13-week net flow", f"{float(kpis['forecast_13_week_total_net_flow']):,.0f} USDm"],
        ["Scenario reserve gap", f"{float(kpis['scenario_maximum_reserve_gap']):,.0f} USDm"],
    ]
    summary_table = Table(summary_data, colWidths=[75 * mm, 55 * mm], hAlign="LEFT")
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF6FF")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#172554")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.extend(
        [
            summary_table,
            Paragraph("Conditional cash outlook", styles["Section"]),
            _cash_chart(forecast),
            Paragraph(
                "Blue center line is the selected-model cash path. Pale lines are the "
                "nominal 90% residual-simulation bounds. The bounds under-covered on the "
                "untouched test and are not guarantees.",
                styles["Small"],
            ),
            PageBreak(),
            Paragraph("Forecast detail", styles["Section"]),
        ]
    )
    forecast_rows = [["Week", "Deposits", "Withdrawals", "Net", "Projected cash"]]
    for row in forecast.itertuples(index=False):
        forecast_rows.append(
            [
                pd.Timestamp(row.forecast_date).strftime("%Y-%m-%d"),
                f"{row.inflows:,.0f}",
                f"{row.outflows:,.0f}",
                f"{row.net_cash_flow:,.0f}",
                f"{row.projected_cash:,.0f}",
            ]
        )
    forecast_table = Table(
        forecast_rows,
        repeatRows=1,
        colWidths=[30 * mm, 30 * mm, 30 * mm, 27 * mm, 34 * mm],
    )
    forecast_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([forecast_table, PageBreak(), Paragraph("Model evidence", styles["Section"])])
    overall = metrics.loc[metrics["horizon_week"].eq(0)].copy()
    metric_rows = [["Split", "Target", "Model", "WAPE", "MAE", "Bias"]]
    for row in overall.itertuples(index=False):
        metric_rows.append(
            [
                row.split,
                row.target,
                row.model,
                f"{row.wape:.2%}",
                f"{row.mae:,.0f}",
                f"{row.bias:,.0f}",
            ]
        )
    metric_table = Table(
        metric_rows, repeatRows=1, colWidths=[22 * mm, 25 * mm, 43 * mm, 20 * mm, 23 * mm, 23 * mm]
    )
    metric_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    story.append(metric_table)
    story.append(Paragraph("Advisory alerts", styles["Section"]))
    if alerts:
        for alert in alerts:
            story.append(
                Paragraph(
                    f"<b>{alert.severity.upper()} - {alert.title}</b><br/>{alert.message}",
                    styles["BodyText"],
                )
            )
            story.append(Spacer(1, 2 * mm))
    else:
        story.append(
            Paragraph("No active local alerts at the configured thresholds.", styles["BodyText"])
        )
    story.extend(
        [
            Paragraph("Limitations and provenance", styles["Section"]),
            Paragraph(
                "Source: U.S. Treasury Bureau of the Fiscal Service Daily Treasury "
                "Statement. Values are observed sovereign cash operations rounded to USD "
                "millions, not corporate revenue or expense. DSO, DPO, DIO, cash conversion "
                "cycle, working capital, and corporate runway are unavailable. Scenarios and "
                "alerts are advisory and never initiate payments.",
                styles["BodyText"],
            ),
            Spacer(1, 5 * mm),
            Paragraph(
                f"Run ID: {run_id}<br/>Forecast origin: {forecast_origin}<br/>"
                f"Generated: {datetime.now(timezone.utc).isoformat()}",
                styles["Small"],
            ),
        ]
    )
    document.build(story, onFirstPage=_page_header_footer, onLaterPages=_page_header_footer)

    reader = PdfReader(str(output))
    if len(reader.pages) < 2:
        raise RuntimeError("Generated PDF is unexpectedly short")
    extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
    required_text = {"CashPilot Treasury Report", "Forecast detail", "Limitations and provenance"}
    missing = required_text - {text for text in required_text if text in extracted}
    if missing:
        raise RuntimeError(f"Generated PDF text validation failed: {sorted(missing)}")


def generate_reports(
    output_root: Path,
    daily: pd.DataFrame,
    weekly: pd.DataFrame,
    forecast: pd.DataFrame,
    metrics: pd.DataFrame,
    kpis: dict[str, object],
    alerts: list[Alert],
    run_id: str,
    forecast_origin: str,
) -> ReportPaths:
    paths = ReportPaths(
        excel=output_root / "excel/cashpilot_treasury_report.xlsx",
        pdf=output_root / "pdf/cashpilot_treasury_report.pdf",
    )
    write_excel_report(paths.excel, daily, weekly, forecast, metrics, kpis, alerts)
    write_pdf_report(paths.pdf, forecast, metrics, kpis, alerts, run_id, forecast_origin)
    return paths
