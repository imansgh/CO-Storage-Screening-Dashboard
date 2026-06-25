"""Tests for the storage capacity scoring engine."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from cssd.capacity_engine import score_capacity
from cssd.models.enums import ReservoirType, StructuralSetting
from cssd.models.formation import FormationData
from cssd.models.scores import CapacityScore


class TestCapacityEngine:
    def test_returns_capacity_score(self, excellent_formation: FormationData) -> None:
        result = score_capacity(excellent_formation)
        assert isinstance(result, CapacityScore)

    def test_excellent_formation_high_score(self, excellent_formation: FormationData) -> None:
        result = score_capacity(excellent_formation)
        assert result.composite >= 75.0

    def test_score_bounded_0_100(self, excellent_formation: FormationData) -> None:
        result = score_capacity(excellent_formation)
        assert 0.0 <= result.composite <= 100.0
        assert 0.0 <= result.porosity_score <= 100.0
        assert 0.0 <= result.net_thickness_score <= 100.0
        assert 0.0 <= result.areal_extent_score <= 100.0

    def test_missing_porosity_uses_neutral(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            net_thickness_m=80.0,
            reservoir_type=ReservoirType.SALINE_AQUIFER,
        )
        result = score_capacity(f)
        assert result.porosity_score == pytest.approx(25.0)

    def test_missing_thickness_uses_neutral(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            porosity=0.20,
            reservoir_type=ReservoirType.SALINE_AQUIFER,
        )
        result = score_capacity(f)
        assert result.net_thickness_score == pytest.approx(25.0)

    def test_trace_not_empty(self, excellent_formation: FormationData) -> None:
        result = score_capacity(excellent_formation)
        assert len(result.trace) > 0

    def test_immutable_result(self, excellent_formation: FormationData) -> None:
        result = score_capacity(excellent_formation)
        with pytest.raises(ValidationError):
            result.composite = 99.0  # type: ignore[misc]

    def test_monotonicity_porosity(self) -> None:
        """Higher porosity must produce equal or higher capacity score."""
        scores = []
        for por in [0.05, 0.10, 0.15, 0.20, 0.25]:
            f = FormationData(formation_id="X", name="Y", porosity=por, net_thickness_m=50.0)
            scores.append(score_capacity(f).porosity_score)
        assert scores == sorted(scores)

    def test_monotonicity_net_thickness(self) -> None:
        """Greater net thickness must produce equal or higher thickness score."""
        scores = []
        for t in [5.0, 20.0, 50.0, 100.0, 200.0]:
            f = FormationData(formation_id="X", name="Y", net_thickness_m=t)
            scores.append(score_capacity(f).net_thickness_score)
        assert scores == sorted(scores)

    def test_saline_aquifer_higher_than_coal_seam(self) -> None:
        f_saline = FormationData(
            formation_id="S",
            name="S",
            reservoir_type=ReservoirType.SALINE_AQUIFER,
            structural_setting=StructuralSetting.ANTICLINE,
        )
        f_coal = FormationData(
            formation_id="C",
            name="C",
            reservoir_type=ReservoirType.COAL_SEAM,
            structural_setting=StructuralSetting.ANTICLINE,
        )
        assert (
            score_capacity(f_saline).areal_extent_score > score_capacity(f_coal).areal_extent_score
        )

    def test_determinism(self, excellent_formation: FormationData) -> None:
        r1 = score_capacity(excellent_formation)
        r2 = score_capacity(excellent_formation)
        assert r1.composite == r2.composite

    def test_all_missing_returns_neutral_composite(self) -> None:
        f = FormationData(formation_id="X", name="Y")
        result = score_capacity(f)
        # All three sub-scores should be neutral (25.0) → composite near 25.0
        assert 20.0 <= result.composite <= 30.0
