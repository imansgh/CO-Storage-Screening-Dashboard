"""Storage capacity scoring engine.

Evaluates how much CO₂ a formation can physically store based on:
  - Effective porosity (void space available for occupancy)
  - Net reservoir thickness (injectable column height)
  - Areal extent proxy (reservoir type × structural setting)

All breakpoints and scores are read from thresholds.yaml.
All weights are read from weights.yaml.

Missing parameters are assigned a neutral default score (25.0) and the
missing parameter name is recorded in the trace for transparency.
"""

from __future__ import annotations

from typing import Any

from cssd.config.loader import ConfigLoader, load_config, piecewise_score
from cssd.models.formation import FormationData
from cssd.models.scores import CapacityScore

__all__ = ["score_capacity"]

_NEUTRAL_SCORE = 25.0  # Score assigned when a parameter is missing.


def score_capacity(
    formation: FormationData,
    config: ConfigLoader | None = None,
) -> CapacityScore:
    """Compute the storage capacity component score for a formation.

    Args:
        formation: Validated formation input data.
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        :class:`CapacityScore` with sub-scores, composite, and calculation trace.
    """
    cfg = config or load_config()
    t = cfg.thresholds
    w = cfg.weights

    sub_w = w["storage_capacity_sub_weights"]
    w_por: float = float(sub_w["porosity"])
    w_net: float = float(sub_w["net_thickness"])
    w_areal: float = float(sub_w["areal_extent_proxy"])

    trace: list[str] = []

    # ── Porosity sub-score ────────────────────────────────────────────────────
    if formation.porosity is not None:
        por_score = piecewise_score(formation.porosity, t["porosity"])
        trace.append(
            f"Porosity: {formation.porosity:.3f} → sub-score {por_score:.1f} "
            f"(weight {w_por:.2f})"
        )
    else:
        por_score = _NEUTRAL_SCORE
        trace.append(
            f"Porosity: not available → neutral sub-score {_NEUTRAL_SCORE:.1f} "
            f"(weight {w_por:.2f})"
        )

    # ── Net thickness sub-score ───────────────────────────────────────────────
    if formation.net_thickness_m is not None:
        thick_score = piecewise_score(formation.net_thickness_m, t["net_thickness"])
        trace.append(
            f"Net thickness: {formation.net_thickness_m:.1f} m → sub-score {thick_score:.1f} "
            f"(weight {w_net:.2f})"
        )
    else:
        thick_score = _NEUTRAL_SCORE
        trace.append(
            f"Net thickness: not available → neutral sub-score {_NEUTRAL_SCORE:.1f} "
            f"(weight {w_net:.2f})"
        )

    # ── Areal extent proxy sub-score ──────────────────────────────────────────
    areal_score = _score_areal_extent(formation, t, trace)
    trace.append(
        f"Areal extent proxy: → sub-score {areal_score:.1f} (weight {w_areal:.2f})"
    )

    # ── Weighted composite ────────────────────────────────────────────────────
    composite = round(
        w_por * por_score + w_net * thick_score + w_areal * areal_score,
        2,
    )
    trace.append(
        f"Capacity composite = "
        f"{w_por:.2f}×{por_score:.1f} + {w_net:.2f}×{thick_score:.1f} + "
        f"{w_areal:.2f}×{areal_score:.1f} = {composite:.1f}"
    )

    return CapacityScore(
        porosity_score=round(por_score, 2),
        net_thickness_score=round(thick_score, 2),
        areal_extent_score=round(areal_score, 2),
        composite=composite,
        trace=trace,
    )


def _score_areal_extent(
    formation: FormationData,
    t: dict[str, Any],
    trace: list[str],
) -> float:
    """Score the areal extent proxy from reservoir type and structural setting."""
    areal_cfg = t["areal_extent_proxy"]
    rt_scores: dict[str, float] = areal_cfg["reservoir_type_scores"]
    struct_mult: dict[str, float] = areal_cfg["structural_setting_multipliers"]

    if formation.reservoir_type is not None:
        rt_score = float(rt_scores.get(formation.reservoir_type.value, rt_scores["unknown"]))
        trace.append(f"  Reservoir type: {formation.reservoir_type.value} → base {rt_score:.1f}")
    else:
        rt_score = float(rt_scores["unknown"])
        trace.append(f"  Reservoir type: not available → base {rt_score:.1f}")

    if formation.structural_setting is not None:
        mult = float(
            struct_mult.get(formation.structural_setting.value, struct_mult["unknown"])
        )
        trace.append(
            f"  Structural setting: {formation.structural_setting.value} → multiplier {mult:.2f}"
        )
    else:
        mult = float(struct_mult["unknown"])
        trace.append(f"  Structural setting: not available → multiplier {mult:.2f}")

    return min(100.0, rt_score * mult)
