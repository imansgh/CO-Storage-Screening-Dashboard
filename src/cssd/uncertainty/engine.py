"""Deterministic uncertainty propagation and sensitivity analysis.

The deterministic pipeline (:func:`cssd.services.pipeline.run_assessment`)
returns a single adjusted score from single-valued inputs. Real screening
inputs are uncertain, and a point score can mask whether a formation sits
safely inside a category or balances on a boundary. This module quantifies
that uncertainty without changing the underlying scoring methodology.

Two complementary, fully deterministic tools are provided:

* :func:`monte_carlo_assessment` — propagates per-parameter input uncertainty
  through the existing pipeline by Monte Carlo sampling, returning the
  distribution of the adjusted score and the probability of each suitability
  category. Given the same inputs, uncertainty specification, seed, and
  config, the result is reproducible bit-for-bit.

* :func:`sensitivity_oat` — a transparent one-at-a-time (local) sensitivity
  analysis: each input is moved to a low and a high value while the others are
  held fixed, ranking the inputs by how much they swing the adjusted score.

Every sampled realisation is clipped to the physical bounds enforced by
:class:`~cssd.models.formation.FormationData`, and sampled reservoir pressure
is additionally clipped to the validator's hydrostatic-consistency window, so
no physically inadmissible formation is ever scored.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np
import numpy.typing as npt

from cssd.config.loader import ConfigLoader, load_config
from cssd.models.formation import FormationData
from cssd.services.pipeline import run_assessment
from cssd.uncertainty.models import (
    Distribution,
    MonteCarloResult,
    ParameterUncertainty,
    SensitivityResult,
)

__all__ = ["monte_carlo_assessment", "sensitivity_oat", "FIELD_BOUNDS"]

FloatArray = npt.NDArray[np.float64]

# Hydrostatic gradient used by the FormationData consistency validator
# (fresh water). Kept in sync with models/formation.py.
_HYDROSTATIC_MPA_PER_M = 0.00981
_HYDROSTATIC_LOW = 0.50
_HYDROSTATIC_HIGH = 2.5

# Smallest positive value substituted for a strictly-positive lower bound so
# that clipping never produces a value the input model would reject.
_EPS = 1e-9

# Continuous fields that may be perturbed, with their (low, high) physical
# bounds and whether the lower bound is exclusive. Mirrors the Field
# constraints declared on FormationData; kept here so sampling is bounded
# without depending on Pydantic re-validation (model_copy does not re-validate).
FIELD_BOUNDS: dict[str, tuple[float, float, bool]] = {
    "depth_m": (0.0, 10_000.0, True),
    "pressure_mpa": (0.0, 200.0, True),
    "temperature_c": (-10.0, 300.0, True),
    "porosity": (0.0, 0.60, False),
    "permeability_md": (0.0, 50_000.0, False),
    "net_thickness_m": (0.0, 2_000.0, True),
    "salinity_g_per_l": (0.0, 400.0, False),
    "caprock_thickness_m": (0.0, 2_000.0, True),
    "distance_to_faults_km": (0.0, 200.0, False),
    "legacy_well_density_per_km2": (0.0, 50.0, False),
}


def _clip_to_bounds(field: str, values: FloatArray) -> FloatArray:
    """Clip an array of sampled values to the model's physical bounds."""
    lo, hi, lo_exclusive = FIELD_BOUNDS[field]
    if lo_exclusive:
        lo = lo + _EPS
    return np.clip(values, lo, hi).astype(np.float64)


def _load_default_uncertainty(config: ConfigLoader) -> dict[str, ParameterUncertainty]:
    """Build a ParameterUncertainty map from uncertainty.yaml defaults."""
    raw: dict[str, Any] = config.uncertainty["defaults"]
    out: dict[str, ParameterUncertainty] = {}
    for field, spec in raw.items():
        out[field] = ParameterUncertainty(
            distribution=Distribution(spec["distribution"]),
            cv=float(spec["cv"]),
        )
    return out


def _sample_field(
    base: float,
    spec: ParameterUncertainty,
    standard_normals: FloatArray,
) -> FloatArray:
    """Map standard-normal draws to samples of one parameter.

    Normal draws are additive with standard deviation ``cv * |base|``.
    Lognormal draws are multiplicative and mean-preserving: the arithmetic
    mean of the samples remains ``base`` regardless of ``cv``.
    """
    if spec.cv == 0.0:
        return np.full_like(standard_normals, base)

    if spec.distribution is Distribution.LOGNORMAL:
        sigma = float(np.sqrt(np.log(1.0 + spec.cv**2)))
        samples = base * np.exp(sigma * standard_normals - 0.5 * sigma**2)
    else:
        sigma = spec.cv * abs(base)
        samples = base + sigma * standard_normals
    return np.asarray(samples, dtype=np.float64)


def monte_carlo_assessment(
    formation: FormationData,
    *,
    uncertainty: dict[str, ParameterUncertainty] | None = None,
    n_samples: int = 1_000,
    seed: int = 42,
    config: ConfigLoader | None = None,
) -> MonteCarloResult:
    """Propagate input uncertainty through the screening pipeline.

    Each *present* continuous input is perturbed according to its
    :class:`ParameterUncertainty`; categorical inputs (reservoir type,
    structural setting, caprock quality) and missing inputs are held fixed.
    The unperturbed pipeline is then run on every realisation and the
    distribution of the adjusted score is summarised.

    Args:
        formation: Validated formation input data (the distribution mean).
        uncertainty: Optional per-field uncertainty overrides. Fields absent
            from this mapping fall back to ``uncertainty.yaml`` defaults; a
            field with ``cv = 0`` is held fixed. Pass an empty dict to hold
            *all* inputs fixed (the result then reproduces the deterministic
            assessment).
        n_samples: Number of Monte Carlo realisations (must be >= 1).
        seed: Seed for ``numpy.random.default_rng``; fixes the result.
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        A :class:`MonteCarloResult` summarising the adjusted-score
        distribution and per-category probabilities.

    Raises:
        ValueError: If ``n_samples`` is less than 1.

    """
    if n_samples < 1:
        raise ValueError("n_samples must be >= 1")

    cfg = config or load_config()
    defaults = _load_default_uncertainty(cfg)
    spec_map = {**defaults, **(uncertainty or {})}

    baseline = run_assessment(formation, cfg)

    # Determine which present fields actually vary, in a fixed (sorted) order
    # so the result is independent of mapping insertion order.
    varying: list[str] = sorted(
        field
        for field in FIELD_BOUNDS
        if getattr(formation, field) is not None
        and spec_map.get(field, ParameterUncertainty()).cv > 0.0
    )

    rng = np.random.default_rng(seed)
    # Draw the full standard-normal matrix up front for determinism.
    normals = (
        rng.standard_normal(size=(len(varying), n_samples))
        if varying
        else np.empty((0, n_samples))
    )

    samples: dict[str, FloatArray] = {}
    for idx, field in enumerate(varying):
        base = float(getattr(formation, field))
        drawn = _sample_field(base, spec_map[field], normals[idx])
        samples[field] = _clip_to_bounds(field, drawn)

    # Enforce hydrostatic-consistency window on sampled pressure so every
    # realisation is a physically admissible formation.
    if "pressure_mpa" in samples or "depth_m" in samples:
        depth_arr = (
            samples["depth_m"]
            if "depth_m" in samples
            else np.full(n_samples, float(formation.depth_m))
            if formation.depth_m is not None
            else None
        )
        if depth_arr is not None and formation.pressure_mpa is not None:
            press_arr = samples.get(
                "pressure_mpa", np.full(n_samples, float(formation.pressure_mpa))
            )
            hydro = depth_arr * _HYDROSTATIC_MPA_PER_M
            press_arr = np.clip(press_arr, _HYDROSTATIC_LOW * hydro, _HYDROSTATIC_HIGH * hydro)
            samples["pressure_mpa"] = _clip_to_bounds("pressure_mpa", press_arr)

    adjusted = np.empty(n_samples, dtype=float)
    categories: list[str] = []
    for i in range(n_samples):
        update = {field: float(samples[field][i]) for field in samples}
        realisation = formation.model_copy(update=update) if update else formation
        assessment = run_assessment(realisation, cfg)
        adjusted[i] = assessment.adjusted_score
        categories.append(assessment.category.value)

    counts = Counter(categories)
    category_probabilities = {
        label: round(counts[label] / n_samples, 4) for label in sorted(counts)
    }

    return MonteCarloResult(
        n_samples=n_samples,
        seed=seed,
        baseline_score=baseline.adjusted_score,
        mean=round(float(np.mean(adjusted)), 2),
        std=round(float(np.std(adjusted, ddof=0)), 2),
        p05=round(float(np.percentile(adjusted, 5)), 2),
        p10=round(float(np.percentile(adjusted, 10)), 2),
        p50=round(float(np.percentile(adjusted, 50)), 2),
        p90=round(float(np.percentile(adjusted, 90)), 2),
        p95=round(float(np.percentile(adjusted, 95)), 2),
        minimum=round(float(np.min(adjusted)), 2),
        maximum=round(float(np.max(adjusted)), 2),
        category_probabilities=category_probabilities,
        perturbed_parameters=varying,
    )


def sensitivity_oat(
    formation: FormationData,
    *,
    perturbation: float = 0.20,
    config: ConfigLoader | None = None,
) -> list[SensitivityResult]:
    """One-at-a-time (local) sensitivity of the adjusted score.

    Each present continuous input is moved to ``(1 - perturbation)`` and
    ``(1 + perturbation)`` times its reported value (clipped to physical
    bounds) while all other inputs are held fixed. Results are returned sorted
    by descending ``swing`` so the caller can build a tornado diagram directly.

    Unlike :func:`monte_carlo_assessment`, this is a deterministic local
    derivative-style probe: it ignores parameter correlations and the shape of
    the input distributions, and reflects only the immediate neighbourhood of
    the reported value. It is fast and fully explainable.

    Args:
        formation: Validated formation input data.
        perturbation: Relative perturbation applied each way (0 < p <= 1).
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        Sensitivity results, one per perturbable present input, sorted by
        descending swing.

    Raises:
        ValueError: If ``perturbation`` is not in the half-open interval (0, 1].

    """
    if not 0.0 < perturbation <= 1.0:
        raise ValueError("perturbation must be in (0, 1]")

    cfg = config or load_config()
    baseline = run_assessment(formation, cfg).adjusted_score

    results: list[SensitivityResult] = []
    for field in FIELD_BOUNDS:
        base_val = getattr(formation, field)
        if base_val is None:
            continue
        base_val = float(base_val)
        low_val = float(_clip_to_bounds(field, np.array([base_val * (1.0 - perturbation)]))[0])
        high_val = float(_clip_to_bounds(field, np.array([base_val * (1.0 + perturbation)]))[0])

        low_score = run_assessment(
            formation.model_copy(update={field: low_val}), cfg
        ).adjusted_score
        high_score = run_assessment(
            formation.model_copy(update={field: high_val}), cfg
        ).adjusted_score

        results.append(
            SensitivityResult(
                parameter=field,
                low_value=round(low_val, 6),
                high_value=round(high_val, 6),
                low_score=low_score,
                high_score=high_score,
                baseline_score=baseline,
                swing=round(abs(high_score - low_score), 2),
            )
        )

    results.sort(key=lambda r: r.swing, reverse=True)
    return results
