"""Enumerated types for CO₂ storage screening.

All string values are human-readable labels used in reports and config files.
"""

from __future__ import annotations

from enum import StrEnum


class ReservoirType(StrEnum):
    """Geological reservoir type for the candidate formation."""

    SALINE_AQUIFER = "saline_aquifer"
    DEPLETED_GAS_FIELD = "depleted_gas_field"
    DEPLETED_OIL_FIELD = "depleted_oil_field"
    COAL_SEAM = "coal_seam"
    BASALT = "basalt"
    SHALE = "shale"
    UNKNOWN = "unknown"


class StructuralSetting(StrEnum):
    """Structural trapping configuration of the candidate formation."""

    ANTICLINE = "anticline"
    STRUCTURAL_TRAP = "structural_trap"
    STRATIGRAPHIC_TRAP = "stratigraphic_trap"
    OPEN_AQUIFER = "open_aquifer"
    FAULT_BOUNDED = "fault_bounded"
    UNKNOWN = "unknown"


class CaprockQuality(StrEnum):
    """Qualitative assessment of caprock integrity and seal competence."""

    EXCELLENT = "excellent"
    GOOD = "good"
    MODERATE = "moderate"
    POOR = "poor"
    UNKNOWN = "unknown"


class SuitabilityCategory(StrEnum):
    """Final suitability classification for a screened formation."""

    EXCELLENT = "Excellent"
    GOOD = "Good"
    MODERATE = "Moderate"
    MARGINAL = "Marginal"
    UNSUITABLE = "Unsuitable"


class RecommendationDecision(StrEnum):
    """Actionable screening decision text."""

    SUITABLE = "Suitable"
    SUITABLE_WITH_CAUTION = "Suitable with caution"
    ADDITIONAL_CHARACTERISATION_REQUIRED = "Additional characterisation required"
    FURTHER_STUDY_REQUIRED = "Further study required"
    NOT_RECOMMENDED = "Not recommended"


class ConfidenceLevel(StrEnum):
    """Overall data confidence band for a screening assessment."""

    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    VERY_LOW = "Very Low"
