"""Tests for the containment security scoring engine."""

from __future__ import annotations

import pytest

from cssd.containment_engine import score_containment
from cssd.models.enums import CaprockQuality
from cssd.models.formation import FormationData
from cssd.models.scores import ContainmentScore


class TestContainmentEngine:
    def test_returns_containment_score(self, excellent_formation: FormationData) -> None:
        result = score_containment(excellent_formation)
        assert isinstance(result, ContainmentScore)

    def test_excellent_formation_high_score(self, excellent_formation: FormationData) -> None:
        result = score_containment(excellent_formation)
        assert result.composite >= 80.0

    def test_score_bounded_0_100(self, excellent_formation: FormationData) -> None:
        result = score_containment(excellent_formation)
        assert 0.0 <= result.composite <= 100.0
        assert 0.0 <= result.caprock_thickness_score <= 100.0
        assert 0.0 <= result.caprock_quality_score <= 100.0
        assert 0.0 <= result.fault_proximity_score <= 100.0
        assert 0.0 <= result.legacy_well_score <= 100.0

    def test_hard_stop_poor_caprock_thin(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            caprock_quality=CaprockQuality.POOR,
            caprock_thickness_m=5.0,
        )
        result = score_containment(f)
        assert result.hard_stop_triggered is True
        assert result.composite == 0.0

    def test_no_hard_stop_poor_caprock_thick(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            caprock_quality=CaprockQuality.POOR,
            caprock_thickness_m=50.0,
        )
        result = score_containment(f)
        assert result.hard_stop_triggered is False

    def test_hard_stop_fault_too_close(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            distance_to_faults_km=0.1,
        )
        result = score_containment(f)
        assert result.hard_stop_triggered is True
        assert result.composite == 0.0

    def test_fault_far_no_hard_stop(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            distance_to_faults_km=5.0,
        )
        result = score_containment(f)
        assert result.hard_stop_triggered is False

    def test_monotonicity_caprock_thickness(self) -> None:
        scores = []
        for t in [3.0, 15.0, 40.0, 80.0, 150.0]:
            f = FormationData(formation_id="X", name="Y", caprock_thickness_m=t)
            scores.append(score_containment(f).caprock_thickness_score)
        # Hard stop at 3.0 gives 0; rest should be non-decreasing
        assert scores[1] <= scores[2] <= scores[3] <= scores[4]

    def test_monotonicity_fault_proximity(self) -> None:
        scores = []
        for d in [0.5, 1.0, 2.0, 5.0, 10.0]:
            f = FormationData(formation_id="X", name="Y", distance_to_faults_km=d)
            scores.append(score_containment(f).fault_proximity_score)
        assert scores == sorted(scores)

    def test_monotonicity_well_density_inverted(self) -> None:
        scores = []
        for d in [0.01, 0.1, 0.3, 0.6, 1.5]:
            f = FormationData(formation_id="X", name="Y", legacy_well_density_per_km2=d)
            scores.append(score_containment(f).legacy_well_score)
        assert scores == sorted(scores, reverse=True)

    def test_excellent_caprock_max_quality_score(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            caprock_quality=CaprockQuality.EXCELLENT,
        )
        result = score_containment(f)
        assert result.caprock_quality_score == pytest.approx(100.0)

    def test_missing_containment_params_neutral(self) -> None:
        f = FormationData(formation_id="X", name="Y")
        result = score_containment(f)
        assert result.caprock_thickness_score == pytest.approx(25.0)
        assert result.hard_stop_triggered is False

    def test_determinism(self, excellent_formation: FormationData) -> None:
        r1 = score_containment(excellent_formation)
        r2 = score_containment(excellent_formation)
        assert r1.composite == r2.composite

    def test_hard_stop_reason_populated(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            distance_to_faults_km=0.1,
        )
        result = score_containment(f)
        assert result.hard_stop_reason is not None
        assert len(result.hard_stop_reason) > 0
