"""Immutable data contracts for uncertainty propagation and sensitivity.

These models describe (a) how each screening input is allowed to vary and
(b) the statistics of the resulting adjusted-score distribution. They are
frozen Pydantic v2 models, consistent with the rest of the package, so that
results are hashable, serialisable, and tamper-proof once produced.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Distribution(StrEnum):
    """Sampling distribution for a single uncertain parameter."""

    NORMAL = "normal"
    LOGNORMAL = "lognormal"


class ParameterUncertainty(BaseModel):
    """Uncertainty specification for one continuous screening parameter.

    Attributes:
        distribution: Sampling family. ``normal`` draws additive Gaussian
            perturbations; ``lognormal`` draws strictly-positive multiplicative
            perturbations (appropriate for permeability and similar
            right-skewed, positive quantities).
        cv: Coefficient of variation (standard deviation divided by the mean),
            dimensionless and non-negative. ``cv = 0`` collapses the
            distribution to a point mass at the reported value, which makes the
            Monte Carlo result reproduce the deterministic assessment exactly.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    distribution: Distribution = Field(default=Distribution.NORMAL)
    cv: float = Field(default=0.0, ge=0.0, le=5.0)


class MonteCarloResult(BaseModel):
    """Summary statistics of a Monte Carlo storage-screening run.

    All score statistics refer to the *adjusted* composite score (after the
    data-confidence penalty), which is the figure used for the final
    suitability category.

    Attributes:
        n_samples: Number of Monte Carlo realisations actually evaluated.
        seed: Random seed used; re-running with the same seed, inputs, and
            config reproduces these statistics bit-for-bit.
        baseline_score: Deterministic adjusted score of the unperturbed input.
        mean: Mean adjusted score across realisations.
        std: Standard deviation of the adjusted score.
        p05, p10, p50, p90, p95: Percentiles of the adjusted score.
        minimum, maximum: Extremes observed across realisations.
        category_probabilities: Probability mass assigned to each suitability
            category label (sums to 1.0 over evaluated realisations).
        perturbed_parameters: Names of the inputs that were varied.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    n_samples: int = Field(..., ge=1)
    seed: int = Field(..., ge=0)
    baseline_score: float = Field(..., ge=0.0, le=100.0)
    mean: float = Field(..., ge=0.0, le=100.0)
    std: float = Field(..., ge=0.0)
    p05: float = Field(..., ge=0.0, le=100.0)
    p10: float = Field(..., ge=0.0, le=100.0)
    p50: float = Field(..., ge=0.0, le=100.0)
    p90: float = Field(..., ge=0.0, le=100.0)
    p95: float = Field(..., ge=0.0, le=100.0)
    minimum: float = Field(..., ge=0.0, le=100.0)
    maximum: float = Field(..., ge=0.0, le=100.0)
    category_probabilities: dict[str, float] = Field(default_factory=dict)
    perturbed_parameters: list[str] = Field(default_factory=list)


class SensitivityResult(BaseModel):
    """One-at-a-time sensitivity of the adjusted score to a single input.

    The input is moved to a low and a high value (a relative perturbation of
    its reported value, clipped to physical bounds) while every other input is
    held fixed. The ``swing`` is the absolute change in adjusted score between
    the two, and is the natural ordering key for a tornado diagram.

    Attributes:
        parameter: Name of the perturbed input field.
        low_value, high_value: Perturbed input values evaluated.
        low_score, high_score: Resulting adjusted scores.
        baseline_score: Adjusted score at the unperturbed value.
        swing: ``abs(high_score - low_score)`` — total score range explored.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    parameter: str = Field(..., min_length=1)
    low_value: float
    high_value: float
    low_score: float = Field(..., ge=0.0, le=100.0)
    high_score: float = Field(..., ge=0.0, le=100.0)
    baseline_score: float = Field(..., ge=0.0, le=100.0)
    swing: float = Field(..., ge=0.0)
