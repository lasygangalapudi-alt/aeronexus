"""PDF export for recovery plans and CSV/JSON export for audit logs."""
from __future__ import annotations

import csv
import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_recovery_plan_pdf(plan: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AeroTitle",
        parent=styles["Title"],
        fontSize=18,
        textColor=colors.HexColor("#071124"),
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "AeroSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#0891B2"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "AeroH2",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#0F1F3D"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body = ParagraphStyle(
        "AeroBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )

    story: list[Any] = []
    story.append(Paragraph(f"AeroNexus Recovery Plan — {plan.get('flight_number', 'N/A')}", title_style))
    story.append(
        Paragraph(
            f"Plan ID: {plan.get('id', '')}  |  Status: {plan.get('status', 'Pending Approval')}  |  "
            f"Mode: {plan.get('llm_mode', 'Demo Mode')}  |  Generated: {plan.get('created_at', '')}",
            sub_style,
        )
    )

    sections = [
        ("1. Disruption Summary", plan.get("disruption_summary", "")),
        ("2. Root Cause Analysis", plan.get("root_cause_analysis", "")),
        ("3. Affected Flights", ", ".join(plan.get("affected_flights", [])) or "None"),
        ("4. Gate Reallocation Recommendations", plan.get("gate_recommendations_summary", "")),
        ("5. Crew Availability Analysis", plan.get("crew_analysis_summary", "")),
        ("6. Baggage Recovery Actions", plan.get("baggage_recovery_summary", "")),
        ("7. Passenger Communication Plan", plan.get("passenger_comm_summary", "")),
        ("8. Operational Risk Assessment", plan.get("risk_assessment", "")),
        ("10. Expected Recovery Impact", plan.get("expected_recovery_impact", "")),
    ]
    for heading, text in sections:
        story.append(Paragraph(heading, h2_style))
        story.append(Paragraph(str(text or "N/A"), body))

    story.append(Paragraph("9. Recommended Action Sequence", h2_style))
    recs = plan.get("recommendations", [])
    if recs:
        table_data = [["#", "Action", "Dept", "Priority", "ETA", "Conf.", "Approval State"]]
        for i, r in enumerate(recs, 1):
            table_data.append(
                [
                    str(i),
                    Paragraph(str(r.get("action", "")), body),
                    str(r.get("responsible_department", "")),
                    str(r.get("priority", "")),
                    str(r.get("estimated_completion_time", "")),
                    f"{r.get('confidence_level', 0)}%",
                    str(r.get("approval_status", "AI Recommended")),
                ]
            )
        tbl = Table(table_data, colWidths=[0.7 * cm, 6.8 * cm, 2.5 * cm, 1.7 * cm, 1.8 * cm, 1.3 * cm, 2.9 * cm])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#071124")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
    else:
        story.append(Paragraph("No action recommendations recorded.", body))

    if plan.get("conflicts_identified"):
        story.append(Paragraph("Detected Conflicts & Constraints", h2_style))
        for c in plan["conflicts_identified"]:
            story.append(Paragraph(f"• {c}", body))

    story.append(Spacer(1, 14))
    story.append(
        Paragraph(
            "NOTE: AI recommendations require human approval by authorized airport operations personnel before execution. "
            "Simulated operational data is explicitly marked throughout AeroNexus.",
            ParagraphStyle("Foot", parent=body, fontSize=7.5, textColor=colors.HexColor("#64748B")),
        )
    )

    doc.build(story)
    return buf.getvalue()


def generate_audit_csv(logs: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Timestamp", "Event", "Event Type", "Severity", "Actor", "Description", "Status", "Flight"])
    for log in logs:
        writer.writerow(
            [
                log.get("timestamp", ""),
                log.get("event", ""),
                log.get("event_type", ""),
                log.get("severity", "Info"),
                log.get("actor", ""),
                log.get("description", ""),
                log.get("status", ""),
                log.get("flight_number", ""),
            ]
        )
    return buf.getvalue()
