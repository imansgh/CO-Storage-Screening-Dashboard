"""Validation tests for the piecewise scoring primitives.

Covers monotonicity, boundary/edge behaviour, the documented good→excellent
step discontinuity, the inverted scorer, the lerp degenerate case, and
numerical stability under extreme inputs. These tests pin the behaviour that
``docs/scientific_review.md`` describes, so any future change to the scoring
math is caught here.
"""

from __future__ import annotations

import math

import pytest

from cssd.config.loader import (
    inverted_piecewise_score,
    load_config,
    piecewise_score,
)

_THRESHOLDS = load_config().thresholds


@pytest.mark.parametrize("block", ["porosity", "net_thickness", "permeability"])
def test_piecewise_is_monotonic_non_decreasing(block: str) -> None:
    t = _THRESHOLDS[block]
    good_max = float(t["breakpoints"]["good_max"])
    xs = [i * good_max / 200.0 for i in range(0, 220)]  # span past good_max
    scores = [piecewise_score(x, t) for x in xs]
    for a, b in zip(scores, scores[1:], strict=False):
        assert b >= a - 1e-9


@pytest.mark.parametrize("block", ["porosity", "net_thickness", "permeability"])
def test_piecewise_bounded_0_100(block: str) -> None:
    t = _THRESHOLDS[block]
    for x in (-1e6, 0.0, 1e6):
        s = piecewise_score(x, t)
        assert 0.0 <= s <= 100.0


def test_floor_and_cap_anchors() -> None:
    t = _THRESHOLDS["permeability"]
    bp, sc = t["breakpoints"], t["scores"]
    # At/below unsuitable_max → floor anchor.
    assert piecewise_score(float(bp["unsuitable_max"]), t) == float(sc["unsuitable"])
    assert piecewise_score(0.0, t) == float(sc["unsuitable"])
    # Just above good_max → excellent cap (documented step).
    assert piecewise_score(float(bp["good_max"]) + 1.0, t) == float(sc["excellent"])


def test_documented_step_at_good_max() -> None:
    """good_max maps to the 'good' anchor; just above jumps to 'excellent'."""
    t = _THRESHOLDS["permeability"]
    good_max = float(t["breakpoints"]["good_max"])
    at = piecewise_score(good_max, t)
    above = piecewise_score(good_max * 1.0001, t)
    assert at == float(t["scores"]["good"])
    assert above == float(t["scores"]["excellent"])
    assert above > at  # non-trivial upward step


def test_inverted_scorer_is_monotonic_non_increasing() -> None:
    t = _THRESHOLDS["legacy_well_density"]
    xs = [i * 0.05 for i in range(0, 60)]
    scores = [inverted_piecewise_score(x, t) for x in xs]
    for a, b in zip(scores, scores[1:], strict=False):
        assert b <= a + 1e-9


def test_lerp_degenerate_interval_returns_low_anchor() -> None:
    from cssd.config.loader import _lerp

    assert _lerp(5.0, 5.0, 5.0, 10.0, 20.0) == 10.0


def test_numerical_stability_extreme_inputs() -> None:
    t = _THRESHOLDS["permeability"]
    for x in (1e-12, 1e12, float(t["breakpoints"]["good_max"])):
        s = piecewise_score(x, t)
        assert math.isfinite(s) and 0.0 <= s <= 100.0
