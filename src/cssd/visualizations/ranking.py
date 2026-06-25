"""Horizontal ranking bar chart for portfolio comparison."""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.models.assessment import StorageAssessment

__all__ = ["ranking_bar_chart"]

_CATEGORY_COLOURS = {
    "Excellent": "#2ecc71",
    "Good": "#27ae60",
    "Moderate": "#f39c12",
    "Marginal": "#e67e22",
    "Unsuitable": "#e74c3c",
}


def ranking_bar_chart(
    assessments: list[StorageAssessment],
    *,
    height: int | None = None,
) -> go.Figure:
    """Create a horizontal bar chart ranking formations by adjusted score.

    Args:
        assessments: List of completed assessments (need not be sorted).
        height: Figure height in pixels. Auto-calculated if None.

    Returns:
        Plotly Figure object.

    """
    sorted_results = sorted(assessments, key=lambda a: a.adjusted_score)
    names = [a.formation_name for a in sorted_results]
    scores = [a.adjusted_score for a in sorted_results]
    categories = [a.category.value for a in sorted_results]
    bar_colours = [_CATEGORY_COLOURS.get(c, "#95a5a6") for c in categories]

    custom_text = [
        f"<b>{n}</b><br>Score: {s:.1f}<br>Category: {c}<br>Decision: {a.recommendation.value}"
        for n, s, c, a in zip(names, scores, categories, sorted_results, strict=True)
    ]

    fig = go.Figure(
        go.Bar(
            x=scores,
            y=names,
            orientation="h",
            marker_color=bar_colours,
            text=[f"{s:.1f}" for s in scores],
            textposition="outside",
            customdata=custom_text,
            hovertemplate="%{customdata}<extra></extra>",
        )
    )
    calc_height = height or max(300, 60 * len(assessments) + 120)
    fig.update_layout(
        title={
            "text": "Portfolio Ranking — Adjusted Suitability Score",
            "x": 0.5,
            "xanchor": "center",
        },
        xaxis={"title": "Adjusted Score (0–100)", "range": [0, 110]},
        yaxis={"title": "", "automargin": True},
        height=calc_height,
        margin={"t": 60, "b": 50, "l": 140, "r": 60},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Arial, sans-serif"},
    )
    return fig
