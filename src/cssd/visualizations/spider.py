"""Spider chart for detailed sub-score profile."""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.models.assessment import StorageAssessment

__all__ = ["spider_chart"]

_SUB_SCORE_LABELS = [
    "Porosity",
    "Net Thickness",
    "Areal Extent",
    "Permeability",
    "Pressure Margin",
    "Temperature",
    "Caprock Thickness",
    "Caprock Quality",
    "Fault Proximity",
    "Legacy Wells",
]


def spider_chart(assessment: StorageAssessment, *, height: int = 500) -> go.Figure:
    """Create a spider chart showing all ten sub-scores.

    Args:
        assessment: Completed storage assessment.
        height: Figure height in pixels.

    Returns:
        Plotly Figure object.

    """
    values = [
        assessment.capacity.porosity_score,
        assessment.capacity.net_thickness_score,
        assessment.capacity.areal_extent_score,
        assessment.injectivity.permeability_score,
        assessment.injectivity.pressure_margin_score,
        assessment.injectivity.temperature_score,
        assessment.containment.caprock_thickness_score,
        assessment.containment.caprock_quality_score,
        assessment.containment.fault_proximity_score,
        assessment.containment.legacy_well_score,
    ]

    labels_closed = _SUB_SCORE_LABELS + [_SUB_SCORE_LABELS[0]]
    values_closed = values + [values[0]]

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=values_closed,
            theta=labels_closed,
            fill="toself",
            fillcolor="rgba(155, 89, 182, 0.20)",
            line={"color": "rgb(155, 89, 182)", "width": 2},
            name=assessment.formation_name,
            hovertemplate="%{theta}: %{r:.1f}<extra></extra>",
        )
    )
    # Threshold ring at 40 (dominant limiting factor threshold)
    threshold_values = [40.0] * (len(_SUB_SCORE_LABELS) + 1)
    fig.add_trace(
        go.Scatterpolar(
            r=threshold_values,
            theta=labels_closed,
            mode="lines",
            line={"color": "rgba(231, 76, 60, 0.5)", "width": 1.5, "dash": "dash"},
            name="Limiting threshold (40)",
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        polar={
            "radialaxis": {
                "visible": True,
                "range": [0, 100],
                "tickfont": {"size": 9},
                "gridcolor": "lightgray",
            },
            "angularaxis": {"tickfont": {"size": 11}},
        },
        title={
            "text": f"Sub-Score Profile — {assessment.formation_name}",
            "x": 0.5,
            "xanchor": "center",
        },
        legend={"orientation": "h", "y": -0.1},
        height=height,
        margin={"t": 70, "b": 70, "l": 80, "r": 80},
        paper_bgcolor="white",
        font={"family": "Arial, sans-serif"},
    )
    return fig
