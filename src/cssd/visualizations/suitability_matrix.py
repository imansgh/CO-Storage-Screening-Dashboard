"""Suitability matrix: capacity vs. containment with injectivity as bubble size."""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.models.assessment import StorageAssessment
from cssd.models.enums import SuitabilityCategory

__all__ = ["suitability_matrix_chart"]

_CATEGORY_COLOURS = {
    SuitabilityCategory.EXCELLENT: "#2ecc71",
    SuitabilityCategory.GOOD: "#27ae60",
    SuitabilityCategory.MODERATE: "#f39c12",
    SuitabilityCategory.MARGINAL: "#e67e22",
    SuitabilityCategory.UNSUITABLE: "#e74c3c",
}


def suitability_matrix_chart(
    assessments: list[StorageAssessment],
    *,
    height: int = 500,
) -> go.Figure:
    """Scatter matrix: capacity score (x) vs containment score (y).

    Bubble size encodes injectivity score. Colour encodes suitability category.

    Args:
        assessments: List of completed assessments.
        height: Figure height in pixels.

    Returns:
        Plotly Figure object.

    """
    fig = go.Figure()

    for cat in SuitabilityCategory:
        subset = [a for a in assessments if a.category == cat]
        if not subset:
            continue
        fig.add_trace(
            go.Scatter(
                x=[a.capacity.composite for a in subset],
                y=[a.containment.composite for a in subset],
                mode="markers+text",
                marker={
                    "size": [max(10, a.injectivity.composite * 0.5) for a in subset],
                    "color": _CATEGORY_COLOURS[cat],
                    "opacity": 0.80,
                    "line": {"color": "white", "width": 1},
                },
                text=[a.formation_name for a in subset],
                textposition="top center",
                textfont={"size": 10},
                name=cat.value,
                customdata=[
                    f"<b>{a.formation_name}</b><br>"
                    f"Capacity: {a.capacity.composite:.1f}<br>"
                    f"Containment: {a.containment.composite:.1f}<br>"
                    f"Injectivity: {a.injectivity.composite:.1f}<br>"
                    f"Adjusted score: {a.adjusted_score:.1f}"
                    for a in subset
                ],
                hovertemplate="%{customdata}<extra></extra>",
            )
        )

    # Quadrant lines
    for val in [50]:
        fig.add_hline(y=val, line_dash="dot", line_color="lightgray", line_width=1)
        fig.add_vline(x=val, line_dash="dot", line_color="lightgray", line_width=1)

    fig.update_layout(
        title={
            "text": "Suitability Matrix (bubble size = Injectivity score)",
            "x": 0.5,
            "xanchor": "center",
        },
        xaxis={"title": "Storage Capacity Score (0–100)", "range": [-5, 105]},
        yaxis={"title": "Containment Security Score (0–100)", "range": [-5, 105]},
        height=height,
        legend={"title": "Category"},
        margin={"t": 70, "b": 60, "l": 70, "r": 30},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Arial, sans-serif"},
    )
    return fig
