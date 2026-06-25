"""Tests for Pydantic data models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from cssd.models.enums import (
    CaprockQuality,
    ConfidenceLevel,
    RecommendationDecision,
    ReservoirType,
    StructuralSetting,
    SuitabilityCategory,
)
from cssd.models.formation import FormationData


class TestFormationData:
    def test_valid_full_formation(self, excellent_formation: FormationData) -> None:
        assert excellent_formation.formation_id == "EXCEL-001"
        assert excellent_formation.depth_m == 2000.0

    def test_minimal_formation(self) -> None:
        f = FormationData(formation_id="MIN-001", name="Minimal")
        assert f.depth_m is None
        assert f.porosity is None

    def test_extra_fields_forbidden(self) -> None:
        with pytest.raises(ValidationError):
            FormationData(formation_id="X", name="Y", unknown_field=1)  # type: ignore[call-arg]

    def test_immutability(self, excellent_formation: FormationData) -> None:
        with pytest.raises(Exception):
            excellent_formation.depth_m = 999.0  # type: ignore[misc]

    def test_invalid_formation_id_pattern(self) -> None:
        with pytest.raises(ValidationError):
            FormationData(formation_id="has spaces!", name="Name")

    def test_invalid_porosity_range(self) -> None:
        with pytest.raises(ValidationError):
            FormationData(formation_id="X", name="Y", porosity=1.5)

    def test_invalid_depth_zero(self) -> None:
        with pytest.raises(ValidationError):
            FormationData(formation_id="X", name="Y", depth_m=0.0)

    def test_pressure_depth_consistency_valid(self) -> None:
        # Valid hydrostatic-consistent pair
        f = FormationData(formation_id="X", name="Y", depth_m=2000.0, pressure_mpa=20.0)
        assert f.depth_m == 2000.0

    def test_pressure_depth_inconsistency_raises(self) -> None:
        with pytest.raises(ValidationError, match="inconsistent"):
            FormationData(formation_id="X", name="Y", depth_m=100.0, pressure_mpa=100.0)

    def test_available_parameters_all_present(self, excellent_formation: FormationData) -> None:
        available = excellent_formation.available_parameters
        assert "depth_m" in available
        assert "porosity" in available
        assert len(available) == 13

    def test_available_parameters_sparse(self, sparse_formation: FormationData) -> None:
        available = sparse_formation.available_parameters
        assert "depth_m" in available
        assert "porosity" not in available

    def test_missing_parameters_sparse(self, sparse_formation: FormationData) -> None:
        missing = sparse_formation.missing_parameters
        assert "porosity" in missing
        assert "permeability_md" in missing

    def test_formation_id_max_length(self) -> None:
        with pytest.raises(ValidationError):
            FormationData(formation_id="A" * 65, name="Name")

    def test_caprock_quality_enum(self) -> None:
        f = FormationData(
            formation_id="X", name="Y", caprock_quality=CaprockQuality.GOOD
        )
        assert f.caprock_quality == CaprockQuality.GOOD

    def test_reservoir_type_enum(self) -> None:
        f = FormationData(
            formation_id="X", name="Y", reservoir_type=ReservoirType.DEPLETED_GAS_FIELD
        )
        assert f.reservoir_type == ReservoirType.DEPLETED_GAS_FIELD


class TestEnums:
    def test_suitability_category_values(self) -> None:
        assert SuitabilityCategory.EXCELLENT.value == "Excellent"
        assert SuitabilityCategory.UNSUITABLE.value == "Unsuitable"

    def test_recommendation_decision_values(self) -> None:
        assert RecommendationDecision.SUITABLE.value == "Suitable"
        assert RecommendationDecision.NOT_RECOMMENDED.value == "Not recommended"

    def test_confidence_level_values(self) -> None:
        assert ConfidenceLevel.HIGH.value == "High"
        assert ConfidenceLevel.VERY_LOW.value == "Very Low"

    def test_caprock_quality_members(self) -> None:
        assert CaprockQuality.POOR.value == "poor"
        assert CaprockQuality.UNKNOWN.value == "unknown"
