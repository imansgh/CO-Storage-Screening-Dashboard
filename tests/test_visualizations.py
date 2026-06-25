"""Tests for the tornado visualisation's delegation to sensitivity_oat.

The tornado chart was refactored to consume
:func:`cssd.uncertainty.engine.sensitivity_oat` so the dashboard and the
uncertainty API share a single, tested definition of sensitivity
(docs/scientific_review.md, weakness W5). These tests pin that contract without
asserting on pixel-level plotly internals.
"""

from __future__ import annotations

import plotly.graph_objects as go

from cssd.models.formation import FormationData
from cssd.services.pipeline import run_assessment
from cssd.uncertainty.engine import sensitivity_oat
from cssd.visualizations import tornado_chart


def _formation() -> FormationData:
    return FormationData(
        formation_id="VIZ-001",
        name="Viz Probe",
        depth_m=2000.0,
        pressure_mpa=20.0,
        temperature_c=70.0,
        porosity=0.20,
        permeability_md=80.0,
        net_thickness_m=60.0,
        caprock_thickness_m=80.0,
        distance_to_faults_km=4.0,
        legacy_well_density_per_km2=0.05,
    )


def test_tornado_chart_returns_figure() -> None:
    fig = tornado_chart(_formation())
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 2  # low and high perturbation traces


def test_tornado_is_deterministic() -> None:
    f = _formation()
    a = tornado_chart(f)
    b = tornado_chart(f)
    assert list(a.data[0].x) == list(b.data[0].x)
    assert list(a.data[1].x) == list(b.data[1].x)
    assert list(a.data[0].y) == list(b.data[0].y)


def test_tornado_bars_match_sensitivity_oat() -> None:
    """Each bar must equal the score delta reported by sensitivity_oat."""
    f = _formation()
    fig = tornado_chart(f, perturbation=0.20)
    results = {r.parameter: r for r in sensitivity_oat(f, perturbation=0.20)}

    # The chart relabels fields; invert that mapping to recover field names.
    from cssd.visualizations.tornado import _FIELD_LABELS

    label_to_field = {v: k for k, v in _FIELD_LABELS.items()}

    low_by_label = dict(zip(fig.data[0].y, fig.data[0].x, strict=True))
    high_by_label = dict(zip(fig.data[1].y, fig.data[1].x, strict=True))

    for label, low_delta in low_by_label.items():
        field = label_to_field[label]
        r = results[field]
        assert low_delta == round(r.low_score - r.baseline_score, 2)
        assert high_by_label[label] == round(r.high_score - r.baseline_score, 2)


def test_tornado_accepts_precomputed_baseline() -> None:
    f = _formation()
    baseline = run_assessment(f)
    fig = tornado_chart(f, baseline)
    assert isinstance(fig, go.Figure)
