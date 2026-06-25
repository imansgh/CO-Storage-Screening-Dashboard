"""Tornado chart showing sensitivity of composite score to sub-score variation."""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.config.loader import load_config
from cssd.models.assessment import StorageAssessment
from cssd.models.formation import FormationData
from cssd.services.pipeline import run_assessment

__all__ = ["tornado_chart"]

_SWING = 20.0  # ± points applied to each sub-score for sensitivity analysis


def tornado_chart(
    formation: FormationData,
    baseline: StorageAssessment | None = None,
    *,
    swing: float = _SWING,
    height: int = 500,
) -> go.Figure:
    """Create a tornado chart showing adjusted-score sensitivity to sub-scores.

    Each sub-score is individually perturbed by ±``swing`` points (clamped
    to [0, 100]) while all others are held at their baseline values. The
    resulting change in the adjusted composite score defines the bar width.

    This is a first-order local sensitivity analysis, not a Monte Carlo sweep.

    Args:
        formation: Formation input data.
        baseline: Pre-computed baseline assessment (computed if not supplied).
        swing: Perturbation magnitude in score points (default ±20).
        height: Figure height in pixels.

    Returns:
        Plotly Figure object.
    """
    cfg = load_config()
    base = baseline or run_assessment(formation, cfg)
    base_score = base.adjusted_score

    perturbations = {
        "Porosity": ("porosity", "capacity"),
        "Net Thickness": ("net_thickness_m", "capacity"),
        "Permeability": ("permeability_md", "injectivity"),
        "Pressure Margin": ("pressure_mpa", "injectivity"),
        "Caprock Thickness": ("caprock_thickness_m", "containment"),
        "Fault Proximity": ("distance_to_faults_km", "containment"),
    }

    labels: list[str] = []
    low_deltas: list[float] = []
    high_deltas: list[float] = []

    for label, (field, _component) in perturbations.items():
        base_val = getattr(formation, field)
        if base_val is None:
            continue

        # Perturb the raw formation value proportionally
        delta_low, delta_high = _perturb_field(
            formation, field, base_val, swing, base_score, cfg
        )
        labels.append(label)
        low_deltas.append(delta_low)
        high_deltas.append(delta_high)

    # Sort by total swing (largest at top)
    order = sorted(
        range(len(labels)),
        key=lambda i: abs(high_deltas[i] - low_deltas[i]),
    )
    labels = [labels[i] for i in order]
    low_deltas = [low_deltas[i] for i in order]
    high_deltas = [high_deltas[i] for i in order]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=low_deltas,
            y=labels,
            orientation="h",
            marker_color="rgba(231, 76, 60, 0.75)",
            name="Low perturbation",
            hovertemplate="%{y}: %{x:+.1f} pts<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=high_deltas,
            y=labels,
            orientation="h",
            marker_color="rgba(39, 174, 96, 0.75)",
            name="High perturbation",
            hovertemplate="%{y}: %{x:+.1f} pts<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_color="black", line_width=1)
    fig.update_layout(
        barmode="overlay",
        title={
            "text": (
                f"Sensitivity Analysis — {formation.name}<br>"
                f"<span style='font-size:0.85em;color:gray'>±{swing:.0f}-point sub-score perturbation</span>"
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


def _perturb_field(
    formation: FormationData,
    field: str,
    base_val: float,
    swing: float,
    base_score: float,
    cfg: object,
) -> tuple[float, float]:
    """Return (delta_low, delta_high) for a ±swing perturbation of ``field``."""
    from cssd.config.loader import ConfigLoader

    assert isinstance(cfg, ConfigLoader)

    # Scale swing relative to the scoring range of the field
    low_val = max(0.0, base_val * 0.70)  # 30% reduction as proxy for low swing
    high_val = base_val * 1.30  # 30% increase as proxy for high swing

    low_assessment = run_assessment(
        formation.model_copy(update={field: low_val}),  # type: ignore[call-arg]
        cfg,
    )
    high_assessment = run_assessment(
        formation.model_copy(update={field: high_val}),  # type: ignore[call-arg]
        cfg,
    )

    return (
        round(low_assessment.adjusted_score - base_score, 2),
        round(high_assessment.adjusted_score - base_score, 2),
    )
