"""Component score models for the CO₂ storage screening pipeline.

Each score object is immutable and carries both the numeric score and the
calculation trace, ensuring every number in the output is explainable.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CapacityScore(BaseModel):
    """Storage capacity sub-scores and their weighted composite.

    Attributes:
        porosity_score: Sub-score for effective porosity (0–100).
        net_thickness_score: Sub-score for net reservoir thickness (0–100).
        areal_extent_score: Sub-score for reservoir type + structural setting proxy (0–100).
        composite: Weighted composite capacity score (0–100).
        trace: Step-by-step calculation explanation.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    porosity_score: float = Field(..., ge=0.0, le=100.0)
    net_thickness_score: float = Field(..., ge=0.0, le=100.0)
    areal_extent_score: float = Field(..., ge=0.0, le=100.0)
    composite: float = Field(..., ge=0.0, le=100.0)
    trace: list[str] = Field(default_factory=list)


class InjectivityScore(BaseModel):
    """Injectivity sub-scores and their weighted composite.

    Attributes:
        permeability_score: Sub-score for effective permeability (0–100).
        pressure_margin_score: Sub-score for injection pressure headroom (0–100).
        temperature_score: Sub-score for reservoir temperature suitability (0–100).
        composite: Weighted composite injectivity score (0–100).
        trace: Step-by-step calculation explanation.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    permeability_score: float = Field(..., ge=0.0, le=100.0)
    pressure_margin_score: float = Field(..., ge=0.0, le=100.0)
    temperature_score: float = Field(..., ge=0.0, le=100.0)
    composite: float = Field(..., ge=0.0, le=100.0)
    trace: list[str] = Field(default_factory=list)


class ContainmentScore(BaseModel):
    """Containment security sub-scores and their weighted composite.

    Attributes:
        caprock_thickness_score: Sub-score for seal thickness (0–100).
        caprock_quality_score: Sub-score for seal integrity (0–100).
        fault_proximity_score: Sub-score for distance to mapped faults (0–100).
        legacy_well_score: Sub-score for legacy well density (0–100).
        composite: Weighted composite containment score (0–100).
        hard_stop_triggered: True if a hard-stop criterion was met.
        hard_stop_reason: Description of the triggered hard stop, if any.
        trace: Step-by-step calculation explanation.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    caprock_thickness_score: float = Field(..., ge=0.0, le=100.0)
    caprock_quality_score: float = Field(..., ge=0.0, le=100.0)
    fault_proximity_score: float = Field(..., ge=0.0, le=100.0)
    legacy_well_score: float = Field(..., ge=0.0, le=100.0)
    composite: float = Field(..., ge=0.0, le=100.0)
    hard_stop_triggered: bool = Field(default=False)
    hard_stop_reason: str | None = Field(default=None)
    trace: list[str] = Field(default_factory=list)


class DataConfidenceScore(BaseModel):
    """Data completeness and confidence assessment.

    Attributes:
        available_count: Number of scored parameters that are not None.
        total_count: Total number of scored parameters.
        confidence_fraction: available_count / total_count (0–1).
        confidence_factor: Penalty multiplier applied to composite score (0–1).
        confidence_level: Human-readable confidence band label.
        missing_parameters: List of parameter names with no data.
        trace: Step-by-step calculation explanation.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    available_count: int = Field(..., ge=0)
    total_count: int = Field(..., ge=1)
    confidence_fraction: float = Field(..., ge=0.0, le=1.0)
    confidence_factor: float = Field(..., ge=0.0, le=1.0)
    confidence_level: str = Field(..., min_length=1)
    missing_parameters: list[str] = Field(default_factory=list)
    trace: list[str] = Field(default_factory=list)
