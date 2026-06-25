"""Waterfall chart showing score contribution by component."""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.config.loader import load_config
from cssd.models.assessment import StorageAssessment

__all__ = ["waterfall_chart"]


def waterfall_chart(assessment: StorageAssessment, *, height: int = 450) -> go.Figure:
    """Create a waterfall chart showing how each component contributes to the raw score.

    Args:
        assessment: Completed storage assessment.
        height: Figure height in pixels.

    Returns:
        Plotly Figure object.

    """
    cfg = load_config()
    cw = cfg.weights["component_weights"]

    cap_contrib = round(float(cw["storage_capacity"]) * assessment.capacity.composite, 2)
    inj_contrib = round(float(cw["injectivity"]) * assessment.injectivity.composite, 2)
    cont_contrib = round(float(cw["containment_security"]) * assessment.containment.composite, 2)
    conf_adjustment = round(assessment.adjusted_score - assessment.raw_score, 2)

    labels = [
        "Storage Capacity",
        "Injectivity",
        "Containment Security",
        "Confidence Penalty",
        "Adjusted Score",
    ]
    values = [cap_contrib, inj_contrib, cont_contrib, conf_adjustment, 0]
    measures = ["relative", "relative", "relative", "relative", "total"]

    colours = []
    for i, m in enumerate(measures):
        if m == "total":
            colours.append("rgb(52, 73, 94)")
        elif values[i] >= 0:
            colours.append("rgb(39, 174, 96)")
        else:
            colours.append("rgb(231, 76, 60)")

    fig = go.Figure(
        go.Waterfall(
            name="Score",
            orientation="v",
            measure=measures,
            x=labels,
            y=values,
            text=[
                f"{v:+.1f}" if m != "total" else f"{assessment.adjusted_score:.1f}"
                for v, m in zip(values, measures, strict=True)
            ],
            textposition="outside",
            connector={"line": {"color": "rgb(63, 63, 63)"}},
            decreasing={"marker": {"color": "rgb(231, 76, 60)"}},
            increasing={"marker": {"color": "rgb(39, 174, 96)"}},
            totals={"marker": {"color": "rgb(52, 73, 94)"}},
        )
    )
    fig.update_layout(
        title={
            "text": f"Score Contribution — {assessment.formation_name}",
            "x": 0.5,
            "xanchor": "center",
        },
        yaxis={"title": "Score contribution (points)", "range": [0, 105]},
        height=height,
        showlegend=False,
        margin={"t": 70, "b": 50, "l": 60, "r": 30},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Arial, sans-serif"},
    )
    return fig
