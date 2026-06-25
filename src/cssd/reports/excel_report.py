"""Excel report generator using openpyxl.

Produces a multi-sheet workbook:
  Sheet 1 – Portfolio Summary (one row per formation, ranked)
  Sheet 2 – Component Scores detail
  Sheet 3 – Calculation Traces (full audit trail)

All header rows use bold formatting and column widths are auto-fitted.
"""

from __future__ import annotations

import io

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from cssd.models.assessment import StorageAssessment

__all__ = ["build_excel"]

_CATEGORY_FILLS = {
    "Excellent": "C8E6C9",
    "Good": "A5D6A7",
    "Moderate": "FFF9C4",
    "Marginal": "FFE0B2",
    "Unsuitable": "FFCDD2",
}

_HEADER_FILL = PatternFill("solid", fgColor="2C3E50")
_HEADER_FONT = Font(bold=True, color="FFFFFF")


def build_excel(assessments: list[StorageAssessment]) -> bytes:
    """Build an Excel workbook for a portfolio of assessments.

    Args:
        assessments: List of completed assessments (will be sorted descending).

    Returns:
        Raw .xlsx bytes.

    """
    sorted_results = sorted(assessments, key=lambda a: a.adjusted_score, reverse=True)
    wb = openpyxl.Workbook()

    _write_summary_sheet(wb, sorted_results)
    _write_component_sheet(wb, sorted_results)
    _write_trace_sheet(wb, sorted_results)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _write_summary_sheet(
    wb: openpyxl.Workbook,
    assessments: list[StorageAssessment],
) -> None:
    ws = wb.active
    assert ws is not None
    ws.title = "Portfolio Summary"

    headers = [
        "Rank",
        "Formation ID",
        "Formation Name",
        "Adjusted Score",
        "Raw Score",
        "Category",
        "Recommendation",
        "Confidence Level",
        "Dominant Limiting Factors",
        "Hard Stops",
        "Assessed At (UTC)",
    ]
    _write_header_row(ws, headers)

    for rank, a in enumerate(assessments, 1):
        row = [
            rank,
            a.formation_id,
            a.formation_name,
            round(a.adjusted_score, 2),
            round(a.raw_score, 2),
            a.category.value,
            a.recommendation.value,
            a.confidence_level if isinstance(a.confidence_level, str) else a.confidence_level.value,
            "; ".join(a.dominant_limiting_factors),
            "; ".join(a.hard_stops_triggered),
            a.assessed_at.strftime("%Y-%m-%d %H:%M UTC"),
        ]
        ws.append(row)
        # Category colour fill on score and category cells
        cat_fill = PatternFill("solid", fgColor=_CATEGORY_FILLS.get(a.category.value, "FFFFFF"))
        for col_idx in [4, 6]:
            ws.cell(row=rank + 1, column=col_idx).fill = cat_fill

    _auto_width(ws)


def _write_component_sheet(
    wb: openpyxl.Workbook,
    assessments: list[StorageAssessment],
) -> None:
    ws = wb.create_sheet("Component Scores")
    headers = [
        "Formation ID",
        "Formation Name",
        "Capacity Composite",
        "Porosity Score",
        "Net Thickness Score",
        "Areal Extent Score",
        "Injectivity Composite",
        "Permeability Score",
        "Pressure Margin Score",
        "Temperature Score",
        "Containment Composite",
        "Caprock Thickness Score",
        "Caprock Quality Score",
        "Fault Proximity Score",
        "Legacy Well Score",
        "Hard Stop Triggered",
        "Confidence Fraction",
        "Confidence Factor",
        "Missing Parameters",
    ]
    _write_header_row(ws, headers)
    for a in assessments:
        ws.append(
            [
                a.formation_id,
                a.formation_name,
                round(a.capacity.composite, 2),
                round(a.capacity.porosity_score, 2),
                round(a.capacity.net_thickness_score, 2),
                round(a.capacity.areal_extent_score, 2),
                round(a.injectivity.composite, 2),
                round(a.injectivity.permeability_score, 2),
                round(a.injectivity.pressure_margin_score, 2),
                round(a.injectivity.temperature_score, 2),
                round(a.containment.composite, 2),
                round(a.containment.caprock_thickness_score, 2),
                round(a.containment.caprock_quality_score, 2),
                round(a.containment.fault_proximity_score, 2),
                round(a.containment.legacy_well_score, 2),
                "Yes" if a.containment.hard_stop_triggered else "No",
                round(a.data_confidence.confidence_fraction, 4),
                round(a.data_confidence.confidence_factor, 4),
                "; ".join(a.data_confidence.missing_parameters),
            ]
        )
    _auto_width(ws)


def _write_trace_sheet(
    wb: openpyxl.Workbook,
    assessments: list[StorageAssessment],
) -> None:
    ws = wb.create_sheet("Calculation Traces")
    _write_header_row(ws, ["Formation ID", "Step", "Trace Line"])
    for a in assessments:
        for i, line in enumerate(a.calculation_trace, 1):
            ws.append([a.formation_id, i, line])
    _auto_width(ws)


def _write_header_row(ws: Worksheet, headers: list[str]) -> None:
    ws.append(headers)
    for cell in ws[1]:
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center", wrap_text=True)


def _auto_width(ws: Worksheet) -> None:
    for col in ws.columns:
        column_index = col[0].column
        if column_index is None:
            continue
        max_len = max((len(str(cell.value or "")) for cell in col), default=8)
        ws.column_dimensions[get_column_letter(column_index)].width = min(max_len + 4, 60)
