"""PDF report generator using reportlab.

Produces a single-formation screening report with:
  - Executive summary block
  - Component score table
  - Dominant constraints
  - Recommendation and required actions
  - Calculation trace (appendix)
"""

from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from cssd.models.assessment import StorageAssessment

__all__ = ["build_pdf"]

_CATEGORY_COLOURS = {
    "Excellent": colors.HexColor("#2ecc71"),
    "Good": colors.HexColor("#27ae60"),
    "Moderate": colors.HexColor("#f39c12"),
    "Marginal": colors.HexColor("#e67e22"),
    "Unsuitable": colors.HexColor("#e74c3c"),
}

_PAGE_W, _PAGE_H = A4
_MARGIN = 20 * mm


def build_pdf(assessment: StorageAssessment) -> bytes:
    """Build a PDF screening report for a single assessment.

    Args:
        assessment: Completed storage assessment.

    Returns:
        Raw PDF bytes.

    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=_MARGIN,
        rightMargin=_MARGIN,
        topMargin=_MARGIN,
        bottomMargin=_MARGIN,
        title=f"CO₂ Storage Screening — {assessment.formation_name}",
        author="CSSD v0.1.0",
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=16, spaceAfter=6)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12, spaceAfter=4)
    body = ParagraphStyle("body", parent=styles["Normal"], fontSize=9, leading=13)
    small = ParagraphStyle(
        "small", parent=styles["Normal"], fontSize=8, leading=12, textColor=colors.grey
    )
    bold_body = ParagraphStyle("bold_body", parent=body, fontName="Helvetica-Bold")

    cat_colour = _CATEGORY_COLOURS.get(assessment.category.value, colors.grey)

    story: list[Flowable] = []

    # ── Title ─────────────────────────────────────────────────────────────────
    story.append(Paragraph("CO₂ Storage Screening Report", h1))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#2C3E50")))
    story.append(Spacer(1, 4 * mm))

    # ── Executive summary ─────────────────────────────────────────────────────
    story.append(Paragraph("Executive Summary", h2))
    exec_data = [
        ["Formation ID", assessment.formation_id],
        ["Formation Name", assessment.formation_name],
        ["Assessed At (UTC)", assessment.assessed_at.strftime("%Y-%m-%d %H:%M")],
        ["Adjusted Score", f"{assessment.adjusted_score:.1f} / 100"],
        ["Raw Score", f"{assessment.raw_score:.1f} / 100"],
        ["Category", assessment.category.value],
        ["Recommendation", assessment.recommendation.value],
        ["Confidence Level", str(assessment.confidence_level)],
    ]
    exec_table = Table(exec_data, colWidths=[55 * mm, 110 * mm])
    exec_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8F9FA"), colors.white]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("BACKGROUND", (1, 5), (1, 5), cat_colour),
                ("TEXTCOLOR", (1, 5), (1, 5), colors.white),
                ("FONTNAME", (1, 5), (1, 5), "Helvetica-Bold"),
            ]
        )
    )
    story.append(exec_table)
    story.append(Spacer(1, 4 * mm))

    # ── Explanation ───────────────────────────────────────────────────────────
    story.append(Paragraph("Assessment Rationale", h2))
    story.append(Paragraph(assessment.explanation, body))
    story.append(Spacer(1, 3 * mm))

    # ── Component scores ──────────────────────────────────────────────────────
    story.append(Paragraph("Component Scores", h2))
    score_data = [
        ["Component", "Composite Score", "Sub-scores"],
        [
            "Storage Capacity",
            f"{assessment.capacity.composite:.1f}",
            f"Porosity: {assessment.capacity.porosity_score:.1f} | "
            f"Thickness: {assessment.capacity.net_thickness_score:.1f} | "
            f"Areal: {assessment.capacity.areal_extent_score:.1f}",
        ],
        [
            "Injectivity",
            f"{assessment.injectivity.composite:.1f}",
            f"Permeability: {assessment.injectivity.permeability_score:.1f} | "
            f"Pressure: {assessment.injectivity.pressure_margin_score:.1f} | "
            f"Temperature: {assessment.injectivity.temperature_score:.1f}",
        ],
        [
            "Containment Security",
            f"{assessment.containment.composite:.1f}",
            f"Caprock Thick: {assessment.containment.caprock_thickness_score:.1f} | "
            f"Caprock Quality: {assessment.containment.caprock_quality_score:.1f} | "
            f"Fault: {assessment.containment.fault_proximity_score:.1f} | "
            f"Wells: {assessment.containment.legacy_well_score:.1f}",
        ],
        [
            "Data Confidence",
            f"{assessment.data_confidence.confidence_fraction:.0%}",
            f"Factor: {assessment.data_confidence.confidence_factor:.4f} | "
            f"Level: {assessment.data_confidence.confidence_level}",
        ],
    ]
    score_table = Table(score_data, colWidths=[45 * mm, 30 * mm, 90 * mm])
    score_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#ECF0F1"), colors.white]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("ALIGN", (1, 0), (1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(score_table)
    story.append(Spacer(1, 3 * mm))

    # ── Dominant limiting factors ──────────────────────────────────────────────
    if assessment.dominant_limiting_factors:
        story.append(Paragraph("Dominant Limiting Factors", h2))
        for factor in assessment.dominant_limiting_factors:
            story.append(Paragraph(f"• {factor}", body))
        story.append(Spacer(1, 3 * mm))

    # ── Hard stops ────────────────────────────────────────────────────────────
    if assessment.hard_stops_triggered:
        story.append(Paragraph("Hard-Stop Criteria Triggered", h2))
        for hs in assessment.hard_stops_triggered:
            story.append(
                Paragraph(
                    f"⚠ {hs}",
                    ParagraphStyle("warn", parent=body, textColor=colors.red),
                )
            )
        story.append(Spacer(1, 3 * mm))

    # ── Required actions ──────────────────────────────────────────────────────
    story.append(Paragraph("Required Actions", h2))
    for action in assessment.required_actions:
        story.append(Paragraph(f"→ {action}", body))
    story.append(Spacer(1, 3 * mm))

    # ── Caution notes ─────────────────────────────────────────────────────────
    if assessment.caution_notes:
        story.append(Paragraph("Caution Notes", h2))
        for note in assessment.caution_notes:
            story.append(Paragraph(f"⚑ {note}", small))
        story.append(Spacer(1, 3 * mm))

    # ── Calculation trace ─────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
    story.append(Paragraph("Calculation Trace (Audit Log)", h2))
    for line in assessment.calculation_trace:
        style = bold_body if line.startswith("===") else small
        story.append(Paragraph(line, style))

    # ── Disclaimer ────────────────────────────────────────────────────────────
    story.append(Spacer(1, 6 * mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    story.append(Spacer(1, 2 * mm))
    disclaimer = (
        "DISCLAIMER: This report is produced by the CO₂ Storage Screening Dashboard, "
        "a transparent preliminary screening tool. Results represent engineering judgements "
        "based on conservative assumptions and publicly available guidelines "
        "(ISO 27914, IPCC SRCCS, NETL Best Practices). They do not constitute a "
        "reservoir simulation, a regulatory approval, "
        "or a bankable resource estimate. All assumptions and thresholds are documented in the "
        "configuration files supplied with the software."
    )
    story.append(Paragraph(disclaimer, small))

    doc.build(story)
    return buf.getvalue()
