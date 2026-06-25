"""Data contracts for CO₂ storage screening."""

from cssd.models.assessment import StorageAssessment
from cssd.models.enums import (
    CaprockQuality,
    ConfidenceLevel,
    RecommendationDecision,
    ReservoirType,
    StructuralSetting,
    SuitabilityCategory,
)
from cssd.models.formation import FormationData
from cssd.models.scores import (
    CapacityScore,
    ContainmentScore,
    DataConfidenceScore,
    InjectivityScore,
)

__all__ = [
    "CaprockQuality",
    "ConfidenceLevel",
    "RecommendationDecision",
    "ReservoirType",
    "StructuralSetting",
    "SuitabilityCategory",
    "FormationData",
    "CapacityScore",
    "InjectivityScore",
    "ContainmentScore",
    "DataConfidenceScore",
    "StorageAssessment",
]
