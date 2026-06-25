"""Tests for the configuration loader and scoring utilities."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from cssd.config.loader import (
    CONFIG_DIR,
    ConfigLoader,
    ConfigValidationError,
    inverted_piecewise_score,
    load_config,
    piecewise_score,
)


class TestConfigLoader:
    def test_load_returns_config_loader(self) -> None:
        cfg = load_config()
        assert isinstance(cfg, ConfigLoader)

    def test_weights_loaded(self) -> None:
        cfg = load_config()
        assert "component_weights" in cfg.weights

    def test_thresholds_loaded(self) -> None:
        cfg = load_config()
        assert "porosity" in cfg.thresholds

    def test_policy_loaded(self) -> None:
        cfg = load_config()
        assert "data_confidence" in cfg.policy

    def test_component_weights_sum_to_one(self) -> None:
        cfg = load_config()
        cw = cfg.weights["component_weights"]
        total = sum(float(v) for v in cw.values())
        assert abs(total - 1.0) < 0.01

    def test_capacity_sub_weights_sum_to_one(self) -> None:
        cfg = load_config()
        sw = cfg.weights["storage_capacity_sub_weights"]
        total = sum(float(v) for v in sw.values())
        assert abs(total - 1.0) < 0.01

    def test_injectivity_sub_weights_sum_to_one(self) -> None:
        cfg = load_config()
        sw = cfg.weights["injectivity_sub_weights"]
        total = sum(float(v) for v in sw.values())
        assert abs(total - 1.0) < 0.01

    def test_containment_sub_weights_sum_to_one(self) -> None:
        cfg = load_config()
        sw = cfg.weights["containment_sub_weights"]
        total = sum(float(v) for v in sw.values())
        assert abs(total - 1.0) < 0.01

    def test_cached_instance_is_same(self) -> None:
        cfg1 = load_config()
        cfg2 = load_config()
        assert cfg1 is cfg2

    def test_reload_clears_cache(self) -> None:
        cfg = ConfigLoader()
        _ = cfg.weights
        cfg.reload()
        assert cfg._weights is None


class TestConfigValidation:
    """Self-consistency checks (docs/scientific_review.md W3 and W4)."""

    def test_packaged_config_is_valid(self) -> None:
        # The shipped configuration must always pass validation.
        load_config().validate()

    def _temp_config(self, tmp_path: Path) -> Path:
        dst = tmp_path / "cfg"
        shutil.copytree(CONFIG_DIR, dst)
        return dst

    def test_weight_group_not_summing_to_one_is_rejected(self, tmp_path: Path) -> None:
        dst = self._temp_config(tmp_path)
        weights = dst / "weights.yaml"
        text = weights.read_text(encoding="utf-8")
        # Break the component-weight sum (0.30 -> 0.50).
        text = text.replace("storage_capacity: 0.30", "storage_capacity: 0.50")
        weights.write_text(text, encoding="utf-8")
        with pytest.raises(ConfigValidationError, match="component_weights"):
            ConfigLoader(dst).validate()

    def test_data_confidence_param_count_drift_is_rejected(self, tmp_path: Path) -> None:
        dst = self._temp_config(tmp_path)
        weights = dst / "weights.yaml"
        text = weights.read_text(encoding="utf-8")
        # Remove one data-confidence parameter (count 13 -> 12) and rebalance so
        # the sum check is not what trips first.
        text = text.replace("  legacy_well_density: 0.07\n", "")
        text = text.replace("  salinity: 0.06", "  salinity: 0.13")
        weights.write_text(text, encoding="utf-8")
        with pytest.raises(ConfigValidationError, match="data_confidence_sub_weights"):
            ConfigLoader(dst).validate()

    def test_excellent_min_must_equal_good_max(self, tmp_path: Path) -> None:
        dst = self._temp_config(tmp_path)
        thresholds = dst / "thresholds.yaml"
        text = thresholds.read_text(encoding="utf-8")
        # Make porosity excellent_min disagree with good_max (both 0.22).
        text = text.replace("    excellent_min: 0.22", "    excellent_min: 0.30", 1)
        thresholds.write_text(text, encoding="utf-8")
        with pytest.raises(ConfigValidationError, match="excellent_min"):
            ConfigLoader(dst).validate()


class TestPiecewiseScore:
    def test_below_unsuitable_returns_zero(self) -> None:
        cfg = load_config()
        score = piecewise_score(0.01, cfg.thresholds["porosity"])
        assert score == pytest.approx(0.0)

    def test_excellent_returns_max(self) -> None:
        cfg = load_config()
        score = piecewise_score(0.30, cfg.thresholds["porosity"])
        assert score == pytest.approx(100.0)

    def test_intermediate_returns_interpolated(self) -> None:
        cfg = load_config()
        # fair_max = 0.15, good_max = 0.22 → 0.185 should be between fair and good scores
        score = piecewise_score(0.185, cfg.thresholds["porosity"])
        assert 50.0 < score < 75.0

    def test_monotonic_over_porosity_range(self) -> None:
        cfg = load_config()
        scores = [
            piecewise_score(p, cfg.thresholds["porosity"]) for p in [0.02, 0.07, 0.12, 0.19, 0.28]
        ]
        assert scores == sorted(scores)


class TestInvertedPiecewiseScore:
    def test_low_density_excellent(self) -> None:
        cfg = load_config()
        score = inverted_piecewise_score(0.01, cfg.thresholds["legacy_well_density"])
        assert score == pytest.approx(100.0)

    def test_high_density_unsuitable(self) -> None:
        cfg = load_config()
        score = inverted_piecewise_score(2.0, cfg.thresholds["legacy_well_density"])
        assert score == pytest.approx(0.0)

    def test_monotonic_inverse(self) -> None:
        cfg = load_config()
        scores = [
            inverted_piecewise_score(d, cfg.thresholds["legacy_well_density"])
            for d in [0.01, 0.15, 0.4, 0.8, 1.5]
        ]
        assert scores == sorted(scores, reverse=True)
