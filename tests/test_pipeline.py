"""Tests for the end-to-end assessment pipeline."""

from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

from cssd.models.assessment import StorageAssessment
from cssd.models.enums import RecommendationDecision, SuitabilityCategory
from cssd.models.formation import FormationData
from cssd.services.batch import run_batch_assessment
from cssd.services.pipeline import run_assessment


class TestRunAssessment:
    def test_returns_storage_assessment(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert isinstance(result, StorageAssessment)

    def test_excellent_formation_scores_excellent(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert result.category == SuitabilityCategory.EXCELLENT

    def test_unsuitable_formation_not_recommended(
        self, unsuitable_formation: FormationData
    ) -> None:
        result = run_assessment(unsuitable_formation)
        assert result.recommendation == RecommendationDecision.NOT_RECOMMENDED

    def test_assessment_formation_id_matches(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert result.formation_id == excellent_formation.formation_id

    def test_assessment_name_matches(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert result.formation_name == excellent_formation.name

    def test_adjusted_score_lte_raw_score(self, moderate_formation: FormationData) -> None:
        result = run_assessment(moderate_formation)
        assert result.adjusted_score <= result.raw_score + 0.01

    def test_hard_stops_populated_for_unsuitable(self, unsuitable_formation: FormationData) -> None:
        result = run_assessment(unsuitable_formation)
        assert len(result.hard_stops_triggered) > 0

    def test_calculation_trace_non_empty(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert len(result.calculation_trace) > 10

    def test_explanation_non_empty(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert len(result.explanation) > 20

    def test_required_actions_list(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert isinstance(result.required_actions, list)
        assert len(result.required_actions) > 0

    def test_component_scores_present(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        assert result.capacity is not None
        assert result.injectivity is not None
        assert result.containment is not None
        assert result.data_confidence is not None

    def test_determinism_same_input_same_output(self, excellent_formation: FormationData) -> None:
        ts = datetime(2026, 1, 1, 12, 0, 0)
        r1 = run_assessment(excellent_formation, assessed_at=ts)
        r2 = run_assessment(excellent_formation, assessed_at=ts)
        assert r1.adjusted_score == r2.adjusted_score
        assert r1.category == r2.category
        assert r1.recommendation == r2.recommendation

    def test_result_is_immutable(self, excellent_formation: FormationData) -> None:
        result = run_assessment(excellent_formation)
        with pytest.raises(ValidationError):
            result.adjusted_score = 0.0  # type: ignore[misc]

    def test_sparse_formation_very_low_confidence(self, sparse_formation: FormationData) -> None:
        result = run_assessment(sparse_formation)
        assert result.data_confidence.confidence_fraction < 0.40

    def test_monotonicity_increasing_porosity(self) -> None:
        scores = []
        for i, por in enumerate([0.05, 0.12, 0.20, 0.28]):
            f = FormationData(
                formation_id=f"MONO-{i:02d}",
                name=f"Monotonicity {por}",
                depth_m=1800.0,
                pressure_mpa=18.0,
                temperature_c=65.0,
                porosity=por,
                permeability_md=50.0,
                net_thickness_m=80.0,
            )
            scores.append(run_assessment(f).adjusted_score)
        assert scores == sorted(scores)

    def test_hard_stop_zero_adjusted_score(self, unsuitable_formation: FormationData) -> None:
        result = run_assessment(unsuitable_formation)
        assert result.adjusted_score == 0.0
        assert result.raw_score == 0.0


class TestRunBatchAssessment:
    def test_batch_returns_list(
        self,
        excellent_formation: FormationData,
        moderate_formation: FormationData,
    ) -> None:
        results = run_batch_assessment([excellent_formation, moderate_formation])
        assert len(results) == 2

    def test_batch_sorted_descending(
        self,
        excellent_formation: FormationData,
        moderate_formation: FormationData,
        unsuitable_formation: FormationData,
    ) -> None:
        results = run_batch_assessment(
            [moderate_formation, excellent_formation, unsuitable_formation]
        )
        scores = [r.adjusted_score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_batch_determinism(
        self,
        excellent_formation: FormationData,
        moderate_formation: FormationData,
    ) -> None:
        r1 = run_batch_assessment([excellent_formation, moderate_formation])
        r2 = run_batch_assessment([excellent_formation, moderate_formation])
        for a, b in zip(r1, r2, strict=True):
            assert a.adjusted_score == b.adjusted_score

    def test_batch_single_formation(self, excellent_formation: FormationData) -> None:
        results = run_batch_assessment([excellent_formation])
        assert len(results) == 1

    def test_batch_all_assessments_are_storage_assessment(
        self,
        excellent_formation: FormationData,
        unsuitable_formation: FormationData,
    ) -> None:
        results = run_batch_assessment([excellent_formation, unsuitable_formation])
        for r in results:
            assert isinstance(r, StorageAssessment)
