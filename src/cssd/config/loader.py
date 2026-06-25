"""YAML configuration loader for the CO₂ storage screening framework.

All scoring parameters, thresholds, weights, and recommendation policies
are read from YAML files. This module provides a cached loader so that
config files are read once per process. An override path mechanism allows
tests to inject alternative configurations without touching the defaults.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

__all__ = ["ConfigLoader", "ConfigValidationError", "load_config", "CONFIG_DIR"]

CONFIG_DIR: Path = Path(__file__).resolve().parent

# Number of parameters that contribute to the data-confidence score. Must equal
# the number of entries in weights.yaml:data_confidence_sub_weights. Validated
# by ConfigLoader.validate().
_EXPECTED_DATA_CONFIDENCE_PARAMS = 13

# Tolerance for weight-sum and breakpoint-equality consistency checks.
_SUM_TOLERANCE = 1e-6


class ConfigValidationError(ValueError):
    """Raised when a loaded configuration violates a structural invariant."""


class ConfigLoader:
    """Loads and exposes the three configuration documents.

    All three YAML files are loaded on first access and cached for the
    lifetime of the instance.

    Args:
        config_dir: Directory containing the three YAML files. Defaults to
            the package config directory.

    """

    def __init__(self, config_dir: Path | None = None) -> None:
        """Initialize the loader with an optional config directory."""
        self._dir = config_dir or CONFIG_DIR
        self._weights: dict[str, Any] | None = None
        self._thresholds: dict[str, Any] | None = None
        self._policy: dict[str, Any] | None = None
        self._uncertainty: dict[str, Any] | None = None
        self._constants: dict[str, Any] | None = None

    def _load_yaml(self, filename: str) -> dict[str, Any]:
        path = self._dir / filename
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"Config root must be a mapping: {path}")
        return raw

    @property
    def weights(self) -> dict[str, Any]:
        """Scoring component weights."""
        if self._weights is None:
            self._weights = self._load_yaml("weights.yaml")
        return self._weights

    @property
    def thresholds(self) -> dict[str, Any]:
        """Parameter scoring thresholds and category boundaries."""
        if self._thresholds is None:
            self._thresholds = self._load_yaml("thresholds.yaml")
        return self._thresholds

    @property
    def policy(self) -> dict[str, Any]:
        """Recommendation policy rules and hard-stop criteria."""
        if self._policy is None:
            self._policy = self._load_yaml("recommendation_policy.yaml")
        return self._policy

    @property
    def uncertainty(self) -> dict[str, Any]:
        """Default per-parameter input uncertainty for Monte Carlo propagation."""
        if self._uncertainty is None:
            self._uncertainty = self._load_yaml("uncertainty.yaml")
        return self._uncertainty

    @property
    def constants(self) -> dict[str, Any]:
        """Engine constants (neutral score, fracture gradient, hard-stop limits)."""
        if self._constants is None:
            self._constants = self._load_yaml("constants.yaml")
        return self._constants

    def reload(self) -> None:
        """Invalidate cached config; next access re-reads from disk."""
        self._weights = None
        self._thresholds = None
        self._policy = None
        self._uncertainty = None
        self._constants = None

    def validate(self) -> None:
        """Check structural invariants across the loaded configuration.

        This is a fail-fast self-consistency check that catches the silent
        mis-configurations flagged in ``docs/scientific_review.md`` (weaknesses
        W3 and W4): weight groups that do not sum to 1.0, a data-confidence
        weight count that has drifted away from the number of scored
        parameters, and the documentation-only ``excellent_min`` breakpoints
        that are meant to equal ``good_max``.

        It reads every config document, so it is the recommended way to verify
        a custom configuration directory before use. The default packaged
        configuration always passes (pinned by ``tests/test_config_loader.py``).

        Raises:
            ConfigValidationError: If any invariant is violated, with a message
                naming the offending section.

        """
        weight_groups = [
            "component_weights",
            "storage_capacity_sub_weights",
            "injectivity_sub_weights",
            "containment_sub_weights",
            "data_confidence_sub_weights",
        ]
        for group in weight_groups:
            total = sum(float(v) for v in self.weights[group].values())
            if abs(total - 1.0) > _SUM_TOLERANCE:
                raise ConfigValidationError(
                    f"weights.yaml: '{group}' must sum to 1.0, got {total:.6f}."
                )

        n_conf = len(self.weights["data_confidence_sub_weights"])
        if n_conf != _EXPECTED_DATA_CONFIDENCE_PARAMS:
            raise ConfigValidationError(
                f"weights.yaml: 'data_confidence_sub_weights' has {n_conf} entries; "
                f"expected {_EXPECTED_DATA_CONFIDENCE_PARAMS} (must match the scored "
                "parameter count used by the risk engine)."
            )

        # The 'excellent_min' breakpoint is documentation only (the scorer caps
        # at 'good_max'); enforce that the two agree so the YAML cannot mislead.
        for block, spec in self.thresholds.items():
            if not isinstance(spec, dict):
                continue
            bp = spec.get("breakpoints")
            if isinstance(bp, dict) and "excellent_min" in bp and "good_max" in bp:
                if abs(float(bp["excellent_min"]) - float(bp["good_max"])) > _SUM_TOLERANCE:
                    raise ConfigValidationError(
                        f"thresholds.yaml: '{block}' has excellent_min "
                        f"({bp['excellent_min']}) != good_max ({bp['good_max']}); "
                        "these must be equal (excellent_min is documentation only)."
                    )


@lru_cache(maxsize=1)
def load_config(config_dir: Path | None = None) -> ConfigLoader:
    """Return a cached ConfigLoader for the default config directory.

    Args:
        config_dir: Optional override directory. Distinct paths produce
            separate cached instances.

    Returns:
        Cached :class:`ConfigLoader` instance.

    """
    return ConfigLoader(config_dir)


def piecewise_score(
    value: float,
    thresholds: dict[str, Any],
    invert: bool = False,
) -> float:
    """Map a continuous value to a [0, 100] score via piecewise linear interpolation.

    Args:
        value: The parameter value to score.
        thresholds: A threshold block from thresholds.yaml containing
            ``breakpoints`` and ``scores`` sub-dicts.
        invert: If True, the scoring direction is reversed (lower value → higher score).

    Returns:
        Score in the range [0.0, 100.0].

    """
    bp = thresholds["breakpoints"]
    sc = thresholds["scores"]

    if invert:
        # Swap direction: use the inverse mapping (e.g., fault proximity)
        value = (
            bp.get("excellent_min", bp.get("good_max", 0.0)) + bp.get("unsuitable_max", 0.0) - value
        )

    unsuitable_max: float = float(bp["unsuitable_max"])
    poor_max: float = float(bp["poor_max"])
    fair_max: float = float(bp["fair_max"])
    good_max: float = float(bp["good_max"])

    s_unsuitable: float = float(sc["unsuitable"])
    s_poor: float = float(sc["poor"])
    s_fair: float = float(sc["fair"])
    s_good: float = float(sc["good"])
    s_excellent: float = float(sc["excellent"])

    if value <= unsuitable_max:
        return s_unsuitable
    if value <= poor_max:
        return _lerp(value, unsuitable_max, poor_max, s_unsuitable, s_poor)
    if value <= fair_max:
        return _lerp(value, poor_max, fair_max, s_poor, s_fair)
    if value <= good_max:
        return _lerp(value, fair_max, good_max, s_fair, s_good)
    return s_excellent


def inverted_piecewise_score(value: float, thresholds: dict[str, Any]) -> float:
    """Score a parameter where lower values are better (e.g., legacy well density).

    Args:
        value: The parameter value to score.
        thresholds: A threshold block from thresholds.yaml with
            ``excellent_max``, ``good_max``, ``fair_max``, ``poor_max``,
            ``unsuitable_min`` breakpoints and corresponding scores.

    Returns:
        Score in the range [0.0, 100.0].

    """
    bp = thresholds["breakpoints"]
    sc = thresholds["scores"]

    excellent_max: float = float(bp["excellent_max"])
    good_max: float = float(bp["good_max"])
    fair_max: float = float(bp["fair_max"])
    poor_max: float = float(bp["poor_max"])

    if value <= excellent_max:
        return float(sc["excellent"])
    if value <= good_max:
        return _lerp(value, excellent_max, good_max, float(sc["excellent"]), float(sc["good"]))
    if value <= fair_max:
        return _lerp(value, good_max, fair_max, float(sc["good"]), float(sc["fair"]))
    if value <= poor_max:
        return _lerp(value, fair_max, poor_max, float(sc["fair"]), float(sc["poor"]))
    return float(sc["unsuitable"])


def _lerp(x: float, x0: float, x1: float, y0: float, y1: float) -> float:
    """Linear interpolation between two score points."""
    if x1 == x0:
        return y0
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
