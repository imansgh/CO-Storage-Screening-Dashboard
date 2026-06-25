"""Tests for the injectivity scoring engine."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from cssd.injectivity_engine import score_injectivity
from cssd.models.formation import FormationData
from cssd.models.scores import InjectivityScore


class TestInjectivityEngine:
    def test_returns_injectivity_score(self, excellent_formation: FormationData) -> None:
        result = score_injectivity(excellent_formation)
        assert isinstance(result, InjectivityScore)

    def test_excellent_formation_high_score(self, excellent_formation: FormationData) -> None:
        result = score_injectivity(excellent_formation)
        assert result.composite >= 70.0

    def test_score_bounded_0_100(self, excellent_formation: FormationData) -> None:
        result = score_injectivity(excellent_formation)
        assert 0.0 <= result.composite <= 100.0
        assert 0.0 <= result.permeability_score <= 100.0
        assert 0.0 <= result.pressure_margin_score <= 100.0
        assert 0.0 <= result.temperature_score <= 100.0

    def test_missing_permeability_uses_neutral(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            depth_m=1500.0,
            pressure_mpa=15.0,
            temperature_c=55.0,
        )
        result = score_injectivity(f)
        assert result.permeability_score == pytest.approx(25.0)

    def test_subcritical_temperature_low_score(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            temperature_c=20.0,  # below supercritical threshold
            depth_m=1200.0,
            pressure_mpa=12.0,
        )
        result = score_injectivity(f)
        assert result.temperature_score == 0.0

    def test_supercritical_temperature_higher_score(self) -> None:
        f_cold = FormationData(formation_id="X", name="Y", temperature_c=32.0)
        f_warm = FormationData(formation_id="X", name="Y", temperature_c=70.0)
        assert (
            score_injectivity(f_warm).temperature_score
            > score_injectivity(f_cold).temperature_score
        )

    def test_high_temperature_penalty(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            temperature_c=145.0,
            depth_m=3000.0,
            pressure_mpa=30.0,
        )
        result = score_injectivity(f)
        assert result.temperature_score == pytest.approx(50.0)

    def test_monotonicity_permeability(self) -> None:
        scores = []
        for k in [0.3, 2.0, 10.0, 50.0, 200.0]:
            f = FormationData(formation_id="X", name="Y", permeability_md=k)
            scores.append(score_injectivity(f).permeability_score)
        assert scores == sorted(scores)

    def test_pressure_margin_computed(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            depth_m=2000.0,
            pressure_mpa=20.0,
        )
        result = score_injectivity(f)
        assert result.pressure_margin_score > 0.0

    def test_overpressured_formation_low_margin(self) -> None:
        f = FormationData(
            formation_id="X",
            name="Y",
            depth_m=1000.0,
            pressure_mpa=17.0,  # close to fracture pressure
        )
        result = score_injectivity(f)
        assert result.pressure_margin_score < 50.0

    def test_determinism(self, excellent_formation: FormationData) -> None:
        r1 = score_injectivity(excellent_formation)
        r2 = score_injectivity(excellent_formation)
        assert r1.composite == r2.composite

    def test_trace_contains_permeability_info(self, excellent_formation: FormationData) -> None:
        result = score_injectivity(excellent_formation)
        assert any("Permeability" in line for line in result.trace)

    def test_immutable_result(self, excellent_formation: FormationData) -> None:
        result = score_injectivity(excellent_formation)
        with pytest.raises(ValidationError):
            result.composite = 0.0  # type: ignore[misc]
