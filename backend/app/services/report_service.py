"""Downloadable PDF (ReportLab) & JSON Report Generator."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_pdf_report(title: str, data_origin: str, sections: List[Dict[str, Any]], limitations: str) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=42, bottomMargin=42, leftMargin=42, rightMargin=42)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "IntelliTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0E7490"),
        spaceAfter=8,
    )
    sub_style = ParagraphStyle(
        "IntelliSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "IntelliH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=10,
        spaceAfter=6,
    )

    story = [
        Paragraph(f"IntelliSys AI — {title}", title_style),
        Paragraph(
            f"Data Classification: <b>{data_origin}</b> | Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} | B.Tech CSE Capstone Research Platform",
            sub_style,
        ),
    ]

    for sec in sections:
        story.append(Paragraph(sec.get("heading", "Section"), h2_style))
        if sec.get("text"):
            story.append(Paragraph(str(sec["text"]), styles["Normal"]))
            story.append(Spacer(1, 6))
        if sec.get("rows"):
            table = Table(sec["rows"], hAlign="LEFT")
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(table)
            story.append(Spacer(1, 8))

    story.append(Paragraph("Disclosed Limitations & Scientific Notes", h2_style))
    story.append(Paragraph(limitations, styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
