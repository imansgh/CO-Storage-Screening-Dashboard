"""Request and response schemas for the FastAPI endpoints.

These schemas mirror the internal Pydantic models but use snake_case JSON
naming and include explicit examples for the OpenAPI documentation.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from cssd.models.enums import (
    CaprockQuality,
    RecommendationDecision,
    ReservoirType,
    StructuralSetting,
    SuitabilityCategory,
)


class FormationRequest(BaseModel):
    """API request body for a single formation assessment."""

    model_config = ConfigDict(extra="forbid")

    formation_id: str = Field(..., examples=["SALINE-001"])
    name: str = Field(..., examples=["Deep Saline Aquifer Alpha"])
    depth_m: float | None = Field(default=None, examples=[1800.0])
    pressure_mpa: float | None = Field(default=None, examples=[18.5])
    temperature_c: float | None = Field(default=None, examples=[65.0])
    porosity: float | None = Field(default=None, examples=[0.18])
    permeability_md: float | None = Field(default=None, examples=[50.0])
    net_thickness_m: float | None = Field(default=None, examples=[80.0])
    salinity_g_per_l: float | None = Field(default=None, examples=[150.0])
    caprock_quality: CaprockQuality | None = Field(default=None, examples=["good"])
    caprock_thickness_m: float | None = Field(default=None, examples=[60.0])
    reservoir_type: ReservoirType | None = Field(default=None, examples=["saline_aquifer"])
    structural_setting: StructuralSetting | None = Field(default=None, examples=["anticline"])
    distance_to_faults_km: float | None = Field(default=None, examples=[5.0])
    legacy_well_density_per_km2: float | None = Field(default=None, examples=[0.05])
    data_quality_notes: str = Field(default="", examples=["Permeability from analogue well."])


class BatchRequest(BaseModel):
    """API request body for batch assessment."""

    model_config = ConfigDict(extra="forbid")

    formations: list[FormationRequest] = Field(..., min_length=1, max_length=50)


class ComponentScoreResponse(BaseModel):
    """Shared structure for component score responses."""

    model_config = ConfigDict(extra="forbid")

    composite: float
    trace: list[str]


class CapacityScoreResponse(ComponentScoreResponse):
    """Capacity component score response with sub-scores."""

    porosity_score: float
    net_thickness_score: float
    areal_extent_score: float


class InjectivityScoreResponse(ComponentScoreResponse):
    """Injectivity component score response with sub-scores."""

    permeability_score: float
    pressure_margin_score: float
    temperature_score: float


class ContainmentScoreResponse(ComponentScoreResponse):
    """Containment component score response with sub-scores."""

    caprock_thickness_score: float
    caprock_quality_score: float
    fault_proximity_score: float
    legacy_well_score: float
    hard_stop_triggered: bool
    hard_stop_reason: str | None


class DataConfidenceResponse(BaseModel):
    """Data-confidence score response."""

    model_config = ConfigDict(extra="forbid")

    available_count: int
    total_count: int
    confidence_fraction: float
    confidence_factor: float
    confidence_level: str
    missing_parameters: list[str]
    trace: list[str]


class AssessmentResponse(BaseModel):
    """API response body for a single formation assessment."""

    model_config = ConfigDict(extra="forbid")

    formation_id: str
    formation_name: str
    assessed_at: datetime
    raw_score: float
    adjusted_score: float
    category: SuitabilityCategory
    recommendation: RecommendationDecision
    confidence_level: str
    explanation: str
    required_actions: list[str]
    caution_notes: list[str]
    dominant_limiting_factors: list[str]
    hard_stops_triggered: list[str]
    capacity: CapacityScoreResponse
    injectivity: InjectivityScoreResponse
    containment: ContainmentScoreResponse
    data_confidence: DataConfidenceResponse
    calculation_trace: list[str]


class BatchResponse(BaseModel):
    """API response body for batch assessment."""

    model_config = ConfigDict(extra="forbid")

    count: int
    assessments: list[AssessmentResponse]


class HealthResponse(BaseModel):
    """Health check response."""

    model_config = ConfigDict(extra="forbid")

    status: str
    version: str


class ConfigResponse(BaseModel):
    """Exported configuration summary."""

    model_config = ConfigDict(extra="forbid")

    component_weights: dict[str, float]
    suitability_categories: dict[str, dict[str, object]]
    hard_stop_criteria: list[str]
