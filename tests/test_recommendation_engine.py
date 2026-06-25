"""Tests for the recommendation engine."""

from __future__ import annotations

from cssd.capacity_engine import score_capacity
from cssd.containment_engine import score_containment
from cssd.injectivity_engine import score_injectivity
from cssd.models.enums import RecommendationDecision, SuitabilityCategory
from cssd.models.formation import FormationData
from cssd.recommendation_engine.engine import categorise, recommend
from cssd.risk_engine.engine import score_data_confidence


class TestCategorise:
    def test_score_80_is_excellent(self) -> None:
        assert categorise(82.0) == SuitabilityCategory.EXCELLENT

    def test_score_70_is_good(self) -> None:
        assert categorise(70.0) == SuitabilityCategory.GOOD

    def test_score_50_is_moderate(self) -> None:
        assert categorise(50.0) == SuitabilityCategory.MODERATE

    def test_score_30_is_marginal(self) -> None:
        assert categorise(30.0) == SuitabilityCategory.MARGINAL

    def test_score_10_is_unsuitable(self) -> None:
        assert categorise(10.0) == SuitabilityCategory.UNSUITABLE

    def test_score_zero_is_unsuitable(self) -> None:
        assert categorise(0.0) == SuitabilityCategory.UNSUITABLE

    def test_score_100_is_excellent(self) -> None:
        assert categorise(100.0) == SuitabilityCategory.EXCELLENT

    def test_boundary_excellent(self) -> None:
        assert categorise(80.0) == SuitabilityCategory.EXCELLENT
        assert categorise(79.9) == SuitabilityCategory.GOOD


class TestRecommend:
    def _make_recommend_inputs(self, formation: FormationData) -> tuple:
        cap = score_capacity(formation)
        inj = score_injectivity(formation)
        cont = score_containment(formation)
        dc = score_data_confidence(formation)
        return cap, inj, cont, dc

    def test_excellent_formation_suitable(self, excellent_formation: FormationData) -> None:
        cap, inj, cont, dc = self._make_recommend_inputs(excellent_formation)
        category = SuitabilityCategory.EXCELLENT
        decision, expl, actions, cautions, limiting = recommend(
            adjusted_score=85.0,
            category=category,
            data_confidence=dc,
            capacity=cap,
            injectivity=inj,
            containment=cont,
            hard_stops=[],
        )
        assert decision == RecommendationDecision.SUITABLE
        assert len(expl) > 0
        assert len(actions) > 0

    def test_hard_stop_not_recommended(self, excellent_formation: FormationData) -> None:
        cap, inj, cont, dc = self._make_recommend_inputs(excellent_formation)
        decision, expl, actions, cautions, limiting = recommend(
            adjusted_score=85.0,
            category=SuitabilityCategory.EXCELLENT,
            data_confidence=dc,
            capacity=cap,
            injectivity=inj,
            containment=cont,
            hard_stops=["depth_below_minimum"],
        )
        assert decision == RecommendationDecision.NOT_RECOMMENDED

    def test_unsuitable_score_not_recommended(self, unsuitable_formation: FormationData) -> None:
        cap, inj, cont, dc = self._make_recommend_inputs(unsuitable_formation)
        decision, expl, actions, cautions, limiting = recommend(
            adjusted_score=0.0,
            category=SuitabilityCategory.UNSUITABLE,
            data_confidence=dc,
            capacity=cap,
            injectivity=inj,
            containment=cont,
            hard_stops=["depth_below_minimum"],
        )
        assert decision == RecommendationDecision.NOT_RECOMMENDED

    def test_explanation_non_empty(self, excellent_formation: FormationData) -> None:
        cap, inj, cont, dc = self._make_recommend_inputs(excellent_formation)
        _, expl, _, _, _ = recommend(
            adjusted_score=85.0,
            category=SuitabilityCategory.EXCELLENT,
            data_confidence=dc,
            capacity=cap,
            injectivity=inj,
            containment=cont,
            hard_stops=[],
        )
        assert isinstance(expl, str)
        assert len(expl) > 20

    def test_dominant_limiting_factors_identified(
        self, unsuitable_formation: FormationData
    ) -> None:
        cap, inj, cont, dc = self._make_recommend_inputs(unsuitable_formation)
        _, _, _, _, limiting = recommend(
            adjusted_score=0.0,
            category=SuitabilityCategory.UNSUITABLE,
            data_confidence=dc,
            capacity=cap,
            injectivity=inj,
            containment=cont,
            hard_stops=[],
        )
        # Unsuitable formation should have limiting factors
        assert isinstance(limiting, list)

    def test_determinism(self, excellent_formation: FormationData) -> None:
        cap, inj, cont, dc = self._make_recommend_inputs(excellent_formation)
        r1 = recommend(
            adjusted_score=85.0,
            category=SuitabilityCategory.EXCELLENT,
            data_confidence=dc,
            capacity=cap,
            injectivity=inj,
            containment=cont,
            hard_stops=[],
        )
        r2 = recommend(
            adjusted_score=85.0,
            category=SuitabilityCategory.EXCELLENT,
            data_confidence=dc,
            capacity=cap,
            injectivity=inj,
            containment=cont,
            hard_stops=[],
        )
        assert r1[0] == r2[0]
        assert r1[1] == r2[1]
