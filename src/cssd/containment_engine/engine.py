"""Containment security scoring engine.

Evaluates the likelihood that injected CO₂ will remain within the intended
storage complex based on:
  - Caprock thickness (seal vertical extent)
  - Caprock quality (seal integrity, permeability, continuity)
  - Fault proximity (potential leakage pathway via fault reactivation)
  - Legacy well density (penetration-driven leakage risk)

Hard-stop logic is enforced here for conditions where containment failure
risk is considered unacceptable regardless of other scores.
"""

from __future__ import annotations

from cssd.config.loader import (
    ConfigLoader,
    inverted_piecewise_score,
    load_config,
    piecewise_score,
)
from cssd.models.formation import FormationData
from cssd.models.scores import ContainmentScore

__all__ = ["score_containment"]


def score_containment(
    formation: FormationData,
    config: ConfigLoader | None = None,
) -> ContainmentScore:
    """Compute the containment security component score for a formation.

    Args:
        formation: Validated formation input data.
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        :class:`ContainmentScore` with sub-scores, composite, hard-stop
        status, and calculation trace.

    """
    cfg = config or load_config()
    t = cfg.thresholds
    w = cfg.weights
    neutral = float(cfg.constants["engine"]["neutral_score"])
    hs_cfg = cfg.constants["hard_stops"]
    caprock_thin_max = float(hs_cfg["caprock_poor_quality_thickness_max_m"])
    fault_min_km = float(hs_cfg["fault_distance_min_km"])

    sub_w = w["containment_sub_weights"]
    w_cap_t: float = float(sub_w["caprock_thickness"])
    w_cap_q: float = float(sub_w["caprock_quality"])
    w_fault: float = float(sub_w["fault_proximity"])
    w_wells: float = float(sub_w["legacy_well_density"])

    trace: list[str] = []
    hard_stop_triggered = False
    hard_stop_reason: str | None = None

    # ── Caprock thickness sub-score ───────────────────────────────────────────
    if formation.caprock_thickness_m is not None:
        cap_t_score = piecewise_score(formation.caprock_thickness_m, t["caprock_thickness"])
        trace.append(
            f"Caprock thickness: {formation.caprock_thickness_m:.1f} m → "
            f"sub-score {cap_t_score:.1f} (weight {w_cap_t:.2f})"
        )
    else:
        cap_t_score = neutral
        trace.append(
            f"Caprock thickness: not available → neutral {neutral:.1f} (weight {w_cap_t:.2f})"
        )

    # ── Caprock quality sub-score ─────────────────────────────────────────────
    if formation.caprock_quality is not None:
        quality_scores: dict[str, float] = t["caprock_quality"]["category_scores"]
        cap_q_score = float(
            quality_scores.get(formation.caprock_quality.value, quality_scores["unknown"])
        )
        trace.append(
            f"Caprock quality: {formation.caprock_quality.value} → "
            f"sub-score {cap_q_score:.1f} (weight {w_cap_q:.2f})"
        )
    else:
        cap_q_score = neutral
        trace.append(
            f"Caprock quality: not available → neutral {neutral:.1f} (weight {w_cap_q:.2f})"
        )

    # Hard stop: poor caprock + thin seal
    if (
        formation.caprock_quality is not None
        and formation.caprock_quality.value == "poor"
        and formation.caprock_thickness_m is not None
        and formation.caprock_thickness_m < caprock_thin_max
    ):
        hard_stop_triggered = True
        hard_stop_reason = (
            f"Hard stop: caprock quality rated 'poor' with thickness < {caprock_thin_max:.0f} m — "
            "containment risk unacceptable."
        )
        trace.append(f"HARD STOP: {hard_stop_reason}")

    # ── Fault proximity sub-score ─────────────────────────────────────────────
    if formation.distance_to_faults_km is not None:
        fault_score = piecewise_score(formation.distance_to_faults_km, t["fault_proximity"])
        trace.append(
            f"Fault proximity: {formation.distance_to_faults_km:.2f} km → "
            f"sub-score {fault_score:.1f} (weight {w_fault:.2f})"
        )
        if formation.distance_to_faults_km < fault_min_km:
            hard_stop_triggered = True
            hs = (
                f"Hard stop: mapped fault within {fault_min_km * 1000:.0f} m — "
                "structural integrity not confirmed."
            )
            if hard_stop_reason is None:
                hard_stop_reason = hs
            trace.append(f"HARD STOP: {hs}")
    else:
        fault_score = neutral
        trace.append(
            f"Fault proximity: not available → neutral {neutral:.1f} (weight {w_fault:.2f})"
        )

    # ── Legacy well density sub-score ─────────────────────────────────────────
    if formation.legacy_well_density_per_km2 is not None:
        well_score = inverted_piecewise_score(
            formation.legacy_well_density_per_km2,
            t["legacy_well_density"],
        )
        trace.append(
            f"Legacy well density: {formation.legacy_well_density_per_km2:.3f} wells/km² → "
            f"sub-score {well_score:.1f} (weight {w_wells:.2f})"
        )
    else:
        well_score = neutral
        trace.append(
            f"Legacy well density: not available → neutral {neutral:.1f} (weight {w_wells:.2f})"
        )

    # ── Weighted composite ────────────────────────────────────────────────────
    composite = round(
        w_cap_t * cap_t_score
        + w_cap_q * cap_q_score
        + w_fault * fault_score
        + w_wells * well_score,
        2,
    )

    if hard_stop_triggered:
        composite = 0.0
        trace.append("Composite overridden to 0.0 due to hard-stop criterion.")
    else:
        trace.append(
            f"Containment composite = "
            f"{w_cap_t:.2f}×{cap_t_score:.1f} + {w_cap_q:.2f}×{cap_q_score:.1f} + "
            f"{w_fault:.2f}×{fault_score:.1f} + {w_wells:.2f}×{well_score:.1f} = {composite:.1f}"
        )

    return ContainmentScore(
        caprock_thickness_score=round(cap_t_score, 2),
        caprock_quality_score=round(cap_q_score, 2),
        fault_proximity_score=round(fault_score, 2),
        legacy_well_score=round(well_score, 2),
        composite=composite,
        hard_stop_triggered=hard_stop_triggered,
        hard_stop_reason=hard_stop_reason,
        trace=trace,
    )
