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

__all__ = ["ConfigLoader", "load_config", "CONFIG_DIR"]

CONFIG_DIR: Path = Path(__file__).resolve().parent


class ConfigLoader:
    """Loads and exposes the three configuration documents.

    All three YAML files are loaded on first access and cached for the
    lifetime of the instance.

    Args:
        config_dir: Directory containing the three YAML files. Defaults to
            the package config directory.
    """

    def __init__(self, config_dir: Path | None = None) -> None:
        self._dir = config_dir or CONFIG_DIR
        self._weights: dict[str, Any] | None = None
        self._thresholds: dict[str, Any] | None = None
        self._policy: dict[str, Any] | None = None
        self._uncertainty: dict[str, Any] | None = None

    def _load_yaml(self, filename: str) -> dict[str, Any]:
        path = self._dir / filename
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"Config root must be a mapping: {path}")
        return raw  # type: ignore[return-value]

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

    def reload(self) -> None:
        """Invalidate cached config; next access re-reads from disk."""
        self._weights = None
        self._thresholds = None
        self._policy = None
        self._uncertainty = None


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
        value = bp.get("excellent_min", bp.get("good_max", 0.0)) + bp.get("unsuitable_max", 0.0) - value  # type: ignore[operator]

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
