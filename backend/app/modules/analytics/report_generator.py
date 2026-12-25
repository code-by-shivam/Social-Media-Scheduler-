import csv
from datetime import datetime, timedelta, timezone
import io
import os
from pathlib import Path
from typing import Any
import uuid
from xml.sax.saxutils import escape
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import get_settings
from app.integrations.analytics.capabilities import METRIC_DEFINITIONS
from app.modules.analytics.models import AnalyticsReport, ReportFormat

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

def sanitize_pdf_text(value: Any) -> str:
    return escape(str(value)) if value is not None else ""



def sanitize_spreadsheet_cell(value: Any) -> Any:
    """Prevent CSV/Excel formula injection by prefixing dangerous leading characters with '."""
    if value is None:
        return "N/A"
    if isinstance(value, (int, float)):
        return value
    text = str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def get_private_reports_dir(organization_id: uuid.UUID) -> Path:
    """Return private per-organization report storage directory (never inside frontend/public)."""
    settings = get_settings()
    base = Path(settings.REPORTS_ROOT).resolve()
    org_dir = base / str(organization_id)
    org_dir.mkdir(parents=True, exist_ok=True)
    return org_dir


def _build_csv_bytes(snapshot: dict[str, Any]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)

    writer.writerow([sanitize_spreadsheet_cell("Report"), sanitize_spreadsheet_cell(snapshot.get("report_name", ""))])
    writer.writerow([sanitize_spreadsheet_cell("Organization"), sanitize_spreadsheet_cell(snapshot.get("organization_name", ""))])
    writer.writerow([sanitize_spreadsheet_cell("Date Range"), sanitize_spreadsheet_cell(f"{snapshot.get('date_from')} to {snapshot.get('date_to')} ({snapshot.get('timezone', 'UTC')})")])
    writer.writerow([])

    # Overview KPIs
    writer.writerow(["Metric", "Value", "Previous Value", "Change %", "Availability", "Note"])
    for key, kpi in (snapshot.get("kpis") or {}).items():
        writer.writerow([
            sanitize_spreadsheet_cell(key),
            sanitize_spreadsheet_cell(kpi.get("value") if kpi.get("value") is not None else "N/A"),
            sanitize_spreadsheet_cell(kpi.get("previous_value") if kpi.get("previous_value") is not None else "N/A"),
            sanitize_spreadsheet_cell(kpi.get("change_percent") if kpi.get("change_percent") is not None else "N/A"),
            sanitize_spreadsheet_cell(kpi.get("availability", "AVAILABLE")),
            sanitize_spreadsheet_cell(kpi.get("reason") or ""),
        ])
    writer.writerow([])

    # Platform breakdown
    writer.writerow(["Platform", "Connected Accounts", "Published Posts", "Impressions", "Reach", "Engagements", "Engagement Rate %", "Clicks"])
    for item in snapshot.get("platform_breakdown") or []:
        writer.writerow([
            sanitize_spreadsheet_cell(item.get("platform")),
            sanitize_spreadsheet_cell(item.get("connected_accounts")),
            sanitize_spreadsheet_cell(item.get("published_posts")),
            sanitize_spreadsheet_cell(item.get("impressions") if item.get("impressions") is not None else "N/A"),
            sanitize_spreadsheet_cell(item.get("reach") if item.get("reach") is not None else "N/A"),
            sanitize_spreadsheet_cell(item.get("engagements") if item.get("engagements") is not None else "N/A"),
            sanitize_spreadsheet_cell(item.get("engagement_rate") if item.get("engagement_rate") is not None else "N/A"),
            sanitize_spreadsheet_cell(item.get("clicks") if item.get("clicks") is not None else "N/A"),
        ])
    writer.writerow([])

    # Post analytics
    writer.writerow(["Post ID", "Caption", "Platform", "Account", "Published At", "Impressions", "Reach", "Engagements", "Engagement Rate %"])
    for post in snapshot.get("top_posts") or []:
        writer.writerow([
            sanitize_spreadsheet_cell(post.get("post_id")),
            sanitize_spreadsheet_cell(post.get("caption_preview")),
            sanitize_spreadsheet_cell(post.get("platform")),
            sanitize_spreadsheet_cell(post.get("account_name")),
            sanitize_spreadsheet_cell(post.get("published_at") or "N/A"),
            sanitize_spreadsheet_cell(post.get("impressions") if post.get("impressions") is not None else "N/A"),
            sanitize_spreadsheet_cell(post.get("reach") if post.get("reach") is not None else "N/A"),
            sanitize_spreadsheet_cell(post.get("engagements") if post.get("engagements") is not None else "N/A"),
            sanitize_spreadsheet_cell(post.get("engagement_rate") if post.get("engagement_rate") is not None else "N/A"),
        ])

    return buf.getvalue().encode("utf-8-sig")


def _style_header_row(ws) -> None:
    fill = PatternFill(start_color="131D2F", end_color="131D2F", fill_type="solid")
    font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font


def _build_xlsx_bytes(snapshot: dict[str, Any]) -> bytes:
    wb = Workbook()
    # Overview sheet
    ws_over = wb.active
    ws_over.title = "Overview"
    ws_over.append(["Metric", "Value", "Previous Value", "Change %", "Availability", "Note"])
    _style_header_row(ws_over)
    for key, kpi in (snapshot.get("kpis") or {}).items():
        ws_over.append([
            sanitize_spreadsheet_cell(key),
            sanitize_spreadsheet_cell(kpi.get("value")),
            sanitize_spreadsheet_cell(kpi.get("previous_value")),
            sanitize_spreadsheet_cell(kpi.get("change_percent")),
            sanitize_spreadsheet_cell(kpi.get("availability")),
            sanitize_spreadsheet_cell(kpi.get("reason") or ""),
        ])

    # Platform Analytics
    ws_plat = wb.create_sheet("Platform Analytics")
    ws_plat.append(["Platform", "Connected Accounts", "Published Posts", "Impressions", "Reach", "Engagements", "Engagement Rate %", "Clicks"])
    _style_header_row(ws_plat)
    for item in snapshot.get("platform_breakdown") or []:
        ws_plat.append([
            sanitize_spreadsheet_cell(item.get("platform")),
            sanitize_spreadsheet_cell(item.get("connected_accounts")),
            sanitize_spreadsheet_cell(item.get("published_posts")),
            sanitize_spreadsheet_cell(item.get("impressions")),
            sanitize_spreadsheet_cell(item.get("reach")),
            sanitize_spreadsheet_cell(item.get("engagements")),
            sanitize_spreadsheet_cell(item.get("engagement_rate")),
            sanitize_spreadsheet_cell(item.get("clicks")),
        ])

    # Account Analytics
    ws_acct = wb.create_sheet("Account Analytics")
    ws_acct.append(["Account", "Platform", "Status", "Followers", "Follower Growth", "Impressions", "Reach", "Engagements", "Published Posts"])
    _style_header_row(ws_acct)
    for acct in snapshot.get("accounts") or []:
        ws_acct.append([
            sanitize_spreadsheet_cell(acct.get("account_name")),
            sanitize_spreadsheet_cell(acct.get("platform")),
            sanitize_spreadsheet_cell(acct.get("status")),
            sanitize_spreadsheet_cell(acct.get("followers")),
            sanitize_spreadsheet_cell(acct.get("follower_growth")),
            sanitize_spreadsheet_cell(acct.get("impressions")),
            sanitize_spreadsheet_cell(acct.get("reach")),
            sanitize_spreadsheet_cell(acct.get("engagements")),
            sanitize_spreadsheet_cell(acct.get("published_posts")),
        ])

    # Post Analytics
    ws_post = wb.create_sheet("Post Analytics")
    ws_post.append(["Post ID", "Caption", "Platform", "Account", "Campaign", "Published At", "Impressions", "Reach", "Engagements", "Engagement Rate %"])
    _style_header_row(ws_post)
    for post in snapshot.get("top_posts") or []:
        ws_post.append([
            sanitize_spreadsheet_cell(post.get("post_id")),
            sanitize_spreadsheet_cell(post.get("caption_preview")),
            sanitize_spreadsheet_cell(post.get("platform")),
            sanitize_spreadsheet_cell(post.get("account_name")),
            sanitize_spreadsheet_cell(post.get("campaign_name") or ""),
            sanitize_spreadsheet_cell(post.get("published_at")),
            sanitize_spreadsheet_cell(post.get("impressions")),
            sanitize_spreadsheet_cell(post.get("reach")),
            sanitize_spreadsheet_cell(post.get("engagements")),
            sanitize_spreadsheet_cell(post.get("engagement_rate")),
        ])

    # Campaign Analytics
    ws_camp = wb.create_sheet("Campaign Analytics")
    ws_camp.append(["Campaign", "Objective", "Status", "Start Date", "End Date", "Total Posts", "Published Posts", "Impressions", "Engagements"])
    _style_header_row(ws_camp)
    for camp in snapshot.get("campaigns") or []:
        ws_camp.append([
            sanitize_spreadsheet_cell(camp.get("name")),
            sanitize_spreadsheet_cell(camp.get("objective")),
            sanitize_spreadsheet_cell(camp.get("status")),
            sanitize_spreadsheet_cell(camp.get("start_date")),
            sanitize_spreadsheet_cell(camp.get("end_date")),
            sanitize_spreadsheet_cell(camp.get("total_posts")),
            sanitize_spreadsheet_cell(camp.get("published_posts")),
            sanitize_spreadsheet_cell(camp.get("impressions")),
            sanitize_spreadsheet_cell(camp.get("engagements")),
        ])

    # Publishing Performance
    ws_pub = wb.create_sheet("Publishing Performance")
    ws_pub.append(["Metric", "Value"])
    _style_header_row(ws_pub)
    pub = snapshot.get("publishing_summary") or {}
    for k in (
        "total_requests",
        "total_targets",
        "successful_targets",
        "failed_targets",
        "partial_jobs",
        "total_retries",
        "success_rate",
        "avg_scheduling_delay_seconds",
    ):
        ws_pub.append([sanitize_spreadsheet_cell(k), sanitize_spreadsheet_cell(pub.get(k))])

    # Metric Definitions
    ws_def = wb.create_sheet("Metric Definitions")
    ws_def.append(["Metric Key", "Definition"])
    _style_header_row(ws_def)
    for k, desc in METRIC_DEFINITIONS.items():
        ws_def.append([sanitize_spreadsheet_cell(k), sanitize_spreadsheet_cell(desc)])

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _add_pdf_page_number(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawRightString(A4[0] - 0.6 * inch, 0.4 * inch, f"Page {doc.page}")
    canvas.restoreState()


def _build_pdf_bytes(snapshot: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SPTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#131D2F"),
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "SPSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "SPH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#365CD8"),
        spaceBefore=10,
        spaceAfter=6,
    )

    story = [
        Paragraph(
            f"SocialPilot — "
            f"{sanitize_pdf_text(snapshot.get('report_name', 'Analytics Report'))}",
            title_style,
        ),
        Paragraph(
            f"Organization: "
            f"{sanitize_pdf_text(snapshot.get('organization_name', ''))} | "
            f"Period: {sanitize_pdf_text(snapshot.get('date_from'))} "
            f"to {sanitize_pdf_text(snapshot.get('date_to'))} "
            f"({sanitize_pdf_text(snapshot.get('timezone', 'UTC'))})",
            sub_style,
        ),
        Paragraph("KPI Summary", h2_style),
    ]

    kpi_rows = [["Metric", "Value", "Change %", "Availability"]]
    for key, kpi in (snapshot.get("kpis") or {}).items():
        kpi_rows.append([
            key,
            str(kpi.get("value") if kpi.get("value") is not None else "N/A"),
            f"{kpi.get('change_percent')}%" if kpi.get("change_percent") is not None else "N/A",
            str(kpi.get("availability", "AVAILABLE")),
        ])
    kpi_table = Table(kpi_rows, colWidths=[1.8 * inch, 1.4 * inch, 1.2 * inch, 2.2 * inch])
    kpi_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#131D2F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ])
    )
    story.append(kpi_table)
    story.append(Spacer(1, 12))

    # Platform Performance
    story.append(Paragraph("Platform Performance", h2_style))
    plat_rows = [["Platform", "Accounts", "Published", "Impressions", "Engagements", "Eng. Rate %"]]
    for item in snapshot.get("platform_breakdown") or []:
        plat_rows.append([
            str(item.get("platform", "")),
            str(item.get("connected_accounts", 0)),
            str(item.get("published_posts", 0)),
            str(item.get("impressions") if item.get("impressions") is not None else "N/A"),
            str(item.get("engagements") if item.get("engagements") is not None else "N/A"),
            str(item.get("engagement_rate") if item.get("engagement_rate") is not None else "N/A"),
        ])
    plat_table = Table(plat_rows, colWidths=[1.2 * inch, 0.8 * inch, 0.9 * inch, 1.2 * inch, 1.2 * inch, 1.3 * inch])
    plat_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#365CD8")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ])
    )
    story.append(plat_table)
    story.append(Spacer(1, 12))

    # Coverage notes & definitions
    story.append(Paragraph("Data Coverage & Metric Definitions", h2_style))
    for note in snapshot.get("coverage_notes") or [
        "All available authorized data included."
    ]:
        story.append(
            Paragraph(
                f"• {sanitize_pdf_text(note)}",
                styles["Normal"],
            )
        )
    story.append(Spacer(1, 8))
    for key, desc in METRIC_DEFINITIONS.items():
        story.append(
            Paragraph(
                f"<b>{sanitize_pdf_text(key)}:</b> "
                f"{sanitize_pdf_text(desc)}",
                styles["Normal"],
            )
        )

    doc.build(story, onFirstPage=_add_pdf_page_number, onLaterPages=_add_pdf_page_number)
    return buf.getvalue()


def generate_report_file(report: AnalyticsReport, snapshot: dict[str, Any]) -> tuple[str, int]:
    """Render report bytes from snapshot and persist them to private report storage."""
    org_dir = get_private_reports_dir(report.organization_id)
    ext = report.file_format.value.lower()
    filename = f"{report.id}.{ext}"
    file_path = org_dir / filename

    if report.file_format == ReportFormat.CSV:
        payload = _build_csv_bytes(snapshot)
    elif report.file_format == ReportFormat.XLSX:
        payload = _build_xlsx_bytes(snapshot)
    elif report.file_format == ReportFormat.PDF:
        payload = _build_pdf_bytes(snapshot)
    else:
        raise ValueError(f"Unsupported report format: {report.file_format}")

    file_path.write_bytes(payload)
    return str(file_path), len(payload)


def cleanup_expired_reports(paths: list[str]) -> int:
    """Remove expired report files from private storage."""
    removed = 0
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
                removed += 1
        except OSError:
            pass
    return removed
