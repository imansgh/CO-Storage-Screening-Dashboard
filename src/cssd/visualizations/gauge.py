"""Gauge chart showing the composite suitability score."""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.models.assessment import StorageAssessment

__all__ = ["gauge_chart"]

_CATEGORY_COLOURS = {
    "Excellent": "#2ecc71",
    "Good": "#27ae60",
    "Moderate": "#f39c12",
    "Marginal": "#e67e22",
    "Unsuitable": "#e74c3c",
}


def gauge_chart(assessment: StorageAssessment, *, height: int = 400) -> go.Figure:
    """Create a gauge chart for the adjusted suitability score.

    Args:
        assessment: Completed storage assessment.
        height: Figure height in pixels.

    Returns:
        Plotly Figure object.

    """
    colour = _CATEGORY_COLOURS.get(assessment.category.value, "#95a5a6")

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=assessment.adjusted_score,
            delta={"reference": assessment.raw_score, "suffix": " (raw)"},
            title={
                "text": (
                    f"<b>{assessment.formation_name}</b><br>"
                    f"<span style='font-size:0.9em;color:gray'>"
                    f"{assessment.category.value} — {assessment.recommendation.value}</span>"
                )
            },
            number={"suffix": " / 100", "font": {"size": 32}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "darkgray"},
                "bar": {"color": colour, "thickness": 0.25},
                "bgcolor": "white",
                "borderwidth": 2,
                "bordercolor": "gray",
                "steps": [
                    {"range": [0, 25], "color": "#fdecea"},
                    {"range": [25, 45], "color": "#fef3e2"},
                    {"range": [45, 65], "color": "#fefde2"},
                    {"range": [65, 80], "color": "#e8f5e9"},
                    {"range": [80, 100], "color": "#c8e6c9"},
                ],
                "threshold": {
                    "line": {"color": colour, "width": 4},
                    "thickness": 0.75,
                    "value": assessment.adjusted_score,
                },
            },
        )
    )
    fig.update_layout(
        height=height,
        margin={"t": 80, "b": 20, "l": 30, "r": 30},
        paper_bgcolor="white",
        font={"family": "Arial, sans-serif"},
    )
    return fig
