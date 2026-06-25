"""Radar chart showing the three primary component scores."""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.models.assessment import StorageAssessment

__all__ = ["radar_chart"]


def radar_chart(assessment: StorageAssessment, *, height: int = 450) -> go.Figure:
    """Create a radar chart of primary component scores.

    Args:
        assessment: Completed storage assessment.
        height: Figure height in pixels.

    Returns:
        Plotly Figure object.

    """
    categories = ["Storage Capacity", "Injectivity", "Containment Security"]
    values = [
        assessment.capacity.composite,
        assessment.injectivity.composite,
        assessment.containment.composite,
    ]
    # Close the polygon
    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=values_closed,
            theta=categories_closed,
            fill="toself",
            fillcolor="rgba(52, 152, 219, 0.25)",
            line={"color": "rgb(52, 152, 219)", "width": 2},
            name=assessment.formation_name,
            hovertemplate="%{theta}: %{r:.1f}<extra></extra>",
        )
    )
    fig.update_layout(
        polar={
            "radialaxis": {
                "visible": True,
                "range": [0, 100],
                "tickfont": {"size": 10},
                "gridcolor": "lightgray",
            },
            "angularaxis": {"tickfont": {"size": 12}},
        },
        title={
            "text": f"Component Scores — {assessment.formation_name}",
            "x": 0.5,
            "xanchor": "center",
        },
        showlegend=False,
        height=height,
        margin={"t": 70, "b": 30, "l": 60, "r": 60},
        paper_bgcolor="white",
        font={"family": "Arial, sans-serif"},
    )
    return fig
