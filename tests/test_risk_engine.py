"""Tests for the risk aggregation and data confidence engine."""

from __future__ import annotations

import pytest

from cssd.capacity_engine import score_capacity
from cssd.containment_engine import score_containment
from cssd.injectivity_engine import score_injectivity
from cssd.models.formation import FormationData
from cssd.risk_engine.engine import score_data_confidence, score_risk


class TestDataConfidence:
    def test_full_data_high_confidence(self, excellent_formation: FormationData) -> None:
        result = score_data_confidence(excellent_formation)
        assert result.confidence_fraction == pytest.approx(13 / 13)
        assert result.confidence_factor == pytest.approx(1.0)

    def test_sparse_data_low_confidence(self, sparse_formation: FormationData) -> None:
        result = score_data_confidence(sparse_formation)
        assert result.confidence_fraction < 0.40
        # Very low confidence → minimum factor
        assert result.confidence_factor < 0.65

    def test_confidence_fraction_bounded(self, excellent_formation: FormationData) -> None:
        result = score_data_confidence(excellent_formation)
        assert 0.0 <= result.confidence_fraction <= 1.0

    def test_confidence_factor_bounded(self, sparse_formation: FormationData) -> None:
        result = score_data_confidence(sparse_formation)
        assert 0.0 <= result.confidence_factor <= 1.0

    def test_missing_parameters_listed(self, sparse_formation: FormationData) -> None:
        result = score_data_confidence(sparse_formation)
        assert "porosity" in result.missing_parameters
        assert "permeability_md" in result.missing_parameters

    def test_full_data_no_missing(self, excellent_formation: FormationData) -> None:
        result = score_data_confidence(excellent_formation)
        assert result.missing_parameters == []

    def test_trace_describes_confidence(self, excellent_formation: FormationData) -> None:
        result = score_data_confidence(excellent_formation)
        assert any("confidence" in line.lower() for line in result.trace)

    def test_determinism(self, excellent_formation: FormationData) -> None:
        r1 = score_data_confidence(excellent_formation)
        r2 = score_data_confidence(excellent_formation)
        assert r1.confidence_factor == r2.confidence_factor


class TestRiskEngine:
    def test_excellent_high_raw_score(self, excellent_formation: FormationData) -> None:
        cap = score_capacity(excellent_formation)
        inj = score_injectivity(excellent_formation)
        cont = score_containment(excellent_formation)
        raw, adj, stops, trace = score_risk(excellent_formation, cap, inj, cont)
        assert raw >= 70.0

    def test_depth_hard_stop(self, unsuitable_formation: FormationData) -> None:
        cap = score_capacity(unsuitable_formation)
        inj = score_injectivity(unsuitable_formation)
        cont = score_containment(unsuitable_formation)
        raw, adj, stops, trace = score_risk(unsuitable_formation, cap, inj, cont)
        assert "depth_below_minimum" in stops
        assert raw == 0.0
        assert adj == 0.0

    def test_adjusted_score_lte_raw_score(self, moderate_formation: FormationData) -> None:
        cap = score_capacity(moderate_formation)
        inj = score_injectivity(moderate_formation)
        cont = score_containment(moderate_formation)
        raw, adj, stops, trace = score_risk(moderate_formation, cap, inj, cont)
        assert adj <= raw + 0.01  # small float tolerance

    def test_adjusted_score_bounded(self, excellent_formation: FormationData) -> None:
        cap = score_capacity(excellent_formation)
        inj = score_injectivity(excellent_formation)
        cont = score_containment(excellent_formation)
        raw, adj, stops, trace = score_risk(excellent_formation, cap, inj, cont)
        assert 0.0 <= raw <= 100.0
        assert 0.0 <= adj <= 100.0

    def test_porosity_hard_stop(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            depth_m=1500.0,
            pressure_mpa=15.0,
            porosity=0.01,
            temperature_c=55.0,
        )
        cap = score_capacity(f)
        inj = score_injectivity(f)
        cont = score_containment(f)
        raw, adj, stops, trace = score_risk(f, cap, inj, cont)
        assert "porosity_negligible" in stops

    def test_permeability_hard_stop(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            depth_m=1500.0,
            pressure_mpa=15.0,
            permeability_md=0.3,
            temperature_c=55.0,
        )
        cap = score_capacity(f)
        inj = score_injectivity(f)
        cont = score_containment(f)
        raw, adj, stops, trace = score_risk(f, cap, inj, cont)
        assert "permeability_negligible" in stops

    def test_determinism(self, excellent_formation: FormationData) -> None:
        cap = score_capacity(excellent_formation)
        inj = score_injectivity(excellent_formation)
        cont = score_containment(excellent_formation)
        r1 = score_risk(excellent_formation, cap, inj, cont)
        r2 = score_risk(excellent_formation, cap, inj, cont)
        assert r1[0] == r2[0]
        assert r1[1] == r2[1]
