"""Final storage assessment output model.

This is the terminal output of the screening pipeline. Every field is
explainable from the component scores and configuration. No black-box
aggregation takes place outside the documented engines.
"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field

from cssd.models.enums import RecommendationDecision, SuitabilityCategory
from cssd.models.scores import (
    CapacityScore,
    ContainmentScore,
    DataConfidenceScore,
    InjectivityScore,
)


class StorageAssessment(BaseModel):
    """Complete screening result for a single candidate formation.

    Attributes:
        formation_id: Unique identifier matching the input FormationData.
        formation_name: Human-readable formation name.
        assessed_at: UTC timestamp of the assessment run.
        raw_score: Composite score before data-confidence penalty (0–100).
        adjusted_score: Composite score after data-confidence penalty (0–100).
        category: Suitability category derived from adjusted_score.
        recommendation: Actionable decision from the recommendation engine.
        confidence_level: Overall data confidence band.
        explanation: Narrative explanation of the recommendation.
        required_actions: Ordered list of required next steps.
        caution_notes: Any advisory caveats attached to the recommendation.
        dominant_limiting_factors: Sub-scores that fell below the limiting threshold.
        hard_stops_triggered: List of hard-stop criterion names that were met.
        capacity: Storage capacity component score.
        injectivity: Injectivity component score.
        containment: Containment security component score.
        data_confidence: Data completeness assessment.
        calculation_trace: Full ordered trace from all engines.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    formation_id: str = Field(..., min_length=1)
    formation_name: str = Field(..., min_length=1)
    assessed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    raw_score: float = Field(..., ge=0.0, le=100.0)
    adjusted_score: float = Field(..., ge=0.0, le=100.0)

    category: SuitabilityCategory
    recommendation: RecommendationDecision
    confidence_level: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    required_actions: list[str] = Field(default_factory=list)
    caution_notes: list[str] = Field(default_factory=list)
    dominant_limiting_factors: list[str] = Field(default_factory=list)
    hard_stops_triggered: list[str] = Field(default_factory=list)

    capacity: CapacityScore
    injectivity: InjectivityScore
    containment: ContainmentScore
    data_confidence: DataConfidenceScore

    calculation_trace: list[str] = Field(default_factory=list)
