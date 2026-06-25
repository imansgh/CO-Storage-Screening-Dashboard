"""Tornado chart showing sensitivity of the adjusted score to each input.

This module is a thin presentation layer over
:func:`cssd.uncertainty.engine.sensitivity_oat`. It deliberately delegates the
sensitivity *definition* to that tested function so the dashboard and the
uncertainty API can never disagree about what "sensitivity" means (this unifies
the previously ad-hoc, undocumented perturbation that lived here; see
``docs/scientific_review.md`` weakness W5).
"""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.config.loader import load_config
from cssd.models.assessment import StorageAssessment
from cssd.models.formation import FormationData
from cssd.uncertainty.engine import sensitivity_oat

__all__ = ["tornado_chart"]

# Default relative one-at-a-time perturbation (±20 % of the reported value),
# matching the default of cssd.uncertainty.engine.sensitivity_oat.
_PERTURBATION = 0.20

# Human-readable axis labels for the perturbable input fields.
_FIELD_LABELS: dict[str, str] = {
    "porosity": "Porosity",
    "net_thickness_m": "Net Thickness",
    "permeability_md": "Permeability",
    "pressure_mpa": "Reservoir Pressure",
    "temperature_c": "Temperature",
    "depth_m": "Depth",
    "caprock_thickness_m": "Caprock Thickness",
    "distance_to_faults_km": "Fault Proximity",
    "salinity_g_per_l": "Salinity",
    "legacy_well_density_per_km2": "Legacy Well Density",
}


def tornado_chart(
    formation: FormationData,
    baseline: StorageAssessment | None = None,
    *,
    perturbation: float = _PERTURBATION,
    height: int = 500,
) -> go.Figure:
    """Create a tornado chart of adjusted-score sensitivity to each input.

    Each present continuous input is moved to ``(1 - perturbation)`` and
    ``(1 + perturbation)`` times its reported value (clipped to physical
    bounds) while the others are held fixed, via
    :func:`cssd.uncertainty.engine.sensitivity_oat`. The signed change in the
    adjusted composite score from the baseline defines each bar, and bars are
    ordered with the largest total swing at the top.

    This is a *local, one-at-a-time* sensitivity: it ignores parameter
    correlations and interaction effects. Use
    :func:`cssd.uncertainty.engine.monte_carlo_assessment` for joint
    uncertainty propagation.

    Args:
        formation: Formation input data.
        baseline: Pre-computed baseline assessment. Accepted for backward
            compatibility and used only for the centre-line score; the
            sensitivity itself is recomputed deterministically.
        perturbation: Relative perturbation applied each way (0 < p <= 1).
        height: Figure height in pixels.

    Returns:
        Plotly Figure object.

    """
    cfg = load_config()
    results = sensitivity_oat(formation, perturbation=perturbation, config=cfg)
    base_score = baseline.adjusted_score if baseline is not None else None

    # sensitivity_oat returns descending swing; reverse so the largest swing
    # renders at the top of a horizontal bar chart.
    results = list(reversed(results))

    labels = [_FIELD_LABELS.get(r.parameter, r.parameter) for r in results]
    low_deltas = [round(r.low_score - r.baseline_score, 2) for r in results]
    high_deltas = [round(r.high_score - r.baseline_score, 2) for r in results]
    if base_score is None and results:
        base_score = results[0].baseline_score

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=low_deltas,
            y=labels,
            orientation="h",
            marker_color="rgba(231, 76, 60, 0.75)",
            name=f"−{perturbation:.0%}",
            hovertemplate="%{y}: %{x:+.1f} pts<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=high_deltas,
            y=labels,
            orientation="h",
            marker_color="rgba(39, 174, 96, 0.75)",
            name=f"+{perturbation:.0%}",
            hovertemplate="%{y}: %{x:+.1f} pts<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_color="black", line_width=1)
    fig.update_layout(
        barmode="overlay",
        title={
            "text": (
                f"Sensitivity Analysis — {formation.name}<br>"
                f"<span style='font-size:0.85em;color:gray'>"
                f"±{perturbation:.0%} one-at-a-time input perturbation</span>"
            ),
            "x": 0.5,
            "xanchor": "center",
        },
        xaxis={"title": "Change in adjusted score (points)"},
        yaxis={"automargin": True},
        legend={"orientation": "h", "y": -0.15},
        height=height,
        margin={"t": 80, "b": 70, "l": 140, "r": 40},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Arial, sans-serif"},
    )
    return fig
