"""Tests for the deterministic uncertainty and sensitivity engine.

Covers reproducibility, the deterministic (zero-uncertainty) limit,
monotonic spread, physical-bound enforcement, category-probability
normalisation, sensitivity ordering, and impossible-input handling.
"""

from __future__ import annotations

import math

import pytest

from cssd.models.formation import FormationData
from cssd.uncertainty import (
    Distribution,
    ParameterUncertainty,
    monte_carlo_assessment,
    sensitivity_oat,
)

# ── Reproducibility ──────────────────────────────────────────────────────────


def test_monte_carlo_is_reproducible(excellent_formation: FormationData) -> None:
    a = monte_carlo_assessment(excellent_formation, n_samples=256, seed=7)
    b = monte_carlo_assessment(excellent_formation, n_samples=256, seed=7)
    assert a == b


def test_monte_carlo_seed_changes_result(excellent_formation: FormationData) -> None:
    a = monte_carlo_assessment(excellent_formation, n_samples=256, seed=1)
    b = monte_carlo_assessment(excellent_formation, n_samples=256, seed=2)
    # Same inputs, different seed: the summary should differ in at least one stat.
    assert (a.mean, a.std, a.p50) != (b.mean, b.std, b.p50)


# ── Deterministic limit ──────────────────────────────────────────────────────


def test_zero_uncertainty_reproduces_baseline(moderate_formation: FormationData) -> None:
    """With every input held fixed, MC collapses to the deterministic score."""
    fixed = {
        f: ParameterUncertainty(cv=0.0)
        for f in (
            "depth_m",
            "pressure_mpa",
            "temperature_c",
            "porosity",
            "permeability_md",
            "net_thickness_m",
            "salinity_g_per_l",
            "caprock_thickness_m",
            "distance_to_faults_km",
            "legacy_well_density_per_km2",
        )
    }
    result = monte_carlo_assessment(moderate_formation, uncertainty=fixed, n_samples=64, seed=3)
    assert result.std == 0.0
    assert result.mean == result.baseline_score
    assert result.perturbed_parameters == []
    # All probability mass on a single category.
    assert max(result.category_probabilities.values()) == 1.0


# ── Spread behaviour ─────────────────────────────────────────────────────────


def test_more_uncertainty_widens_spread(excellent_formation: FormationData) -> None:
    narrow = monte_carlo_assessment(
        excellent_formation,
        uncertainty={"porosity": ParameterUncertainty(cv=0.05)},
        n_samples=512,
        seed=11,
    )
    wide = monte_carlo_assessment(
        excellent_formation,
        uncertainty={"porosity": ParameterUncertainty(cv=0.30)},
        n_samples=512,
        seed=11,
    )
    assert wide.std >= narrow.std


# ── Physical bounds and normalisation ────────────────────────────────────────


def test_scores_stay_in_range_under_extreme_cv(moderate_formation: FormationData) -> None:
    result = monte_carlo_assessment(
        moderate_formation,
        uncertainty={
            "porosity": ParameterUncertainty(cv=2.0),
            "permeability_md": ParameterUncertainty(distribution=Distribution.LOGNORMAL, cv=2.0),
        },
        n_samples=512,
        seed=5,
    )
    assert 0.0 <= result.minimum <= result.maximum <= 100.0
    assert 0.0 <= result.p05 <= result.p50 <= result.p95 <= 100.0


def test_category_probabilities_sum_to_one(moderate_formation: FormationData) -> None:
    result = monte_carlo_assessment(moderate_formation, n_samples=400, seed=9)
    assert math.isclose(sum(result.category_probabilities.values()), 1.0, abs_tol=1e-6)


def test_only_present_parameters_are_perturbed(sparse_formation: FormationData) -> None:
    result = monte_carlo_assessment(sparse_formation, n_samples=128, seed=4)
    # sparse_formation only supplies depth, pressure, temperature.
    assert set(result.perturbed_parameters) <= {"depth_m", "pressure_mpa", "temperature_c"}


# ── Numerical stability ──────────────────────────────────────────────────────


def test_large_sample_is_finite_and_stable(excellent_formation: FormationData) -> None:
    result = monte_carlo_assessment(excellent_formation, n_samples=3000, seed=21)
    for v in (result.mean, result.std, result.p10, result.p50, result.p90):
        assert math.isfinite(v)
    assert result.minimum <= result.mean <= result.maximum


# ── Sensitivity (one-at-a-time) ──────────────────────────────────────────────


def test_sensitivity_sorted_by_descending_swing(excellent_formation: FormationData) -> None:
    results = sensitivity_oat(excellent_formation, perturbation=0.2)
    swings = [r.swing for r in results]
    assert swings == sorted(swings, reverse=True)
    assert all(r.swing >= 0.0 for r in results)
    assert all(r.baseline_score == results[0].baseline_score for r in results)


def test_sensitivity_skips_missing_parameters(sparse_formation: FormationData) -> None:
    results = sensitivity_oat(sparse_formation)
    params = {r.parameter for r in results}
    assert params <= {"depth_m", "pressure_mpa", "temperature_c"}


# ── Impossible inputs ────────────────────────────────────────────────────────


def test_invalid_n_samples_raises(excellent_formation: FormationData) -> None:
    with pytest.raises(ValueError, match="n_samples"):
        monte_carlo_assessment(excellent_formation, n_samples=0)


@pytest.mark.parametrize("p", [0.0, -0.1, 1.5])
def test_invalid_perturbation_raises(excellent_formation: FormationData, p: float) -> None:
    with pytest.raises(ValueError, match="perturbation"):
        sensitivity_oat(excellent_formation, perturbation=p)
