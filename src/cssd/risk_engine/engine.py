"""Risk and composite score aggregation engine.

Aggregates the three component scores (capacity, injectivity, containment)
into a raw composite score using configurable weights, then applies the
data-confidence penalty to produce the adjusted score.

Additional depth-based hard stops and porosity/permeability hard stops
are evaluated here.

The data-confidence score is also computed in this module.
"""

from __future__ import annotations

from cssd.config.loader import ConfigLoader, load_config, piecewise_score
from cssd.models.formation import FormationData
from cssd.models.scores import (
    CapacityScore,
    ContainmentScore,
    DataConfidenceScore,
    InjectivityScore,
)

__all__ = ["score_risk", "score_data_confidence"]

_TOTAL_SCORED_PARAMS = 13  # matches weights.yaml data_confidence_sub_weights keys


def score_data_confidence(
    formation: FormationData,
    config: ConfigLoader | None = None,
) -> DataConfidenceScore:
    """Compute the data confidence score for a formation.

    Args:
        formation: Validated formation input data.
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        :class:`DataConfidenceScore` describing data completeness and penalty factor.

    """
    cfg = config or load_config()
    policy = cfg.policy["data_confidence"]

    available = formation.available_parameters
    missing = formation.missing_parameters
    available_count = len(available)
    total_count = _TOTAL_SCORED_PARAMS
    confidence_fraction = available_count / total_count

    high_threshold: float = float(policy["high_threshold"])
    medium_threshold: float = float(policy["medium_threshold"])
    low_threshold: float = float(policy["low_threshold"])
    high_factor: float = float(policy["high_factor"])
    medium_factor: float = float(policy["medium_factor"])
    low_factor: float = float(policy["low_factor"])
    minimum_factor: float = float(policy["minimum_factor"])

    trace: list[str] = [
        f"Data confidence: {available_count}/{total_count} parameters available "
        f"({confidence_fraction:.1%})."
    ]

    if confidence_fraction >= high_threshold:
        factor = high_factor
        label = policy["confidence_labels"]["high"]
    elif confidence_fraction >= medium_threshold:
        # Linear ramp from medium_factor to high_factor
        frac = (confidence_fraction - medium_threshold) / (high_threshold - medium_threshold)
        factor = medium_factor + frac * (high_factor - medium_factor)
        label = policy["confidence_labels"]["medium"]
    elif confidence_fraction >= low_threshold:
        frac = (confidence_fraction - low_threshold) / (medium_threshold - low_threshold)
        factor = low_factor + frac * (medium_factor - low_factor)
        label = policy["confidence_labels"]["low"]
    else:
        factor = minimum_factor
        label = policy["confidence_labels"]["very_low"]

    factor = round(factor, 4)
    trace.append(f"Confidence level: {label}")
    trace.append(f"Confidence penalty factor: {factor:.4f}")
    if missing:
        trace.append(f"Missing parameters: {', '.join(missing)}")

    return DataConfidenceScore(
        available_count=available_count,
        total_count=total_count,
        confidence_fraction=round(confidence_fraction, 4),
        confidence_factor=factor,
        confidence_level=label,
        missing_parameters=missing,
        trace=trace,
    )


def score_risk(
    formation: FormationData,
    capacity: CapacityScore,
    injectivity: InjectivityScore,
    containment: ContainmentScore,
    config: ConfigLoader | None = None,
) -> tuple[float, float, list[str], list[str]]:
    """Aggregate component scores into raw and adjusted composite scores.

    Also checks depth, porosity, and permeability hard stops.

    Args:
        formation: Validated formation input data.
        capacity: Capacity component score.
        injectivity: Injectivity component score.
        containment: Containment component score (may include hard stops).
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        Tuple of (raw_score, adjusted_score, hard_stops_triggered, trace).

    """
    cfg = config or load_config()
    w = cfg.weights
    t = cfg.thresholds
    hs_cfg = cfg.constants["hard_stops"]
    depth_min = float(hs_cfg["depth_min_m"])
    porosity_min = float(hs_cfg["porosity_min_fraction"])
    permeability_min = float(hs_cfg["permeability_min_md"])
    depth_info_score = float(cfg.constants["engine"]["depth_informational_score"])

    cw = w["component_weights"]
    w_cap: float = float(cw["storage_capacity"])
    w_inj: float = float(cw["injectivity"])
    w_cont: float = float(cw["containment_security"])

    hard_stops: list[str] = []
    trace: list[str] = []

    # ── Hard stops from depth ─────────────────────────────────────────────────
    if formation.depth_m is not None and formation.depth_m < depth_min:
        hs = (
            f"Hard stop: depth {formation.depth_m:.0f} m < {depth_min:.0f} m — "
            "CO₂ unlikely to reach supercritical conditions."
        )
        hard_stops.append("depth_below_minimum")
        trace.append(f"HARD STOP: {hs}")

    # ── Hard stops from porosity ──────────────────────────────────────────────
    if formation.porosity is not None and formation.porosity < porosity_min:
        hs = (
            f"Hard stop: porosity {formation.porosity:.3f} < {porosity_min:.2f} — "
            "insufficient storage capacity for practical injection."
        )
        hard_stops.append("porosity_negligible")
        trace.append(f"HARD STOP: {hs}")

    # ── Hard stops from permeability ──────────────────────────────────────────
    if formation.permeability_md is not None and formation.permeability_md < permeability_min:
        hs = (
            f"Hard stop: permeability {formation.permeability_md:.2f} mD "
            f"< {permeability_min:.1f} mD — formation effectively impermeable."
        )
        hard_stops.append("permeability_negligible")
        trace.append(f"HARD STOP: {hs}")

    # ── Hard stops from containment engine ───────────────────────────────────
    if containment.hard_stop_triggered:
        hard_stops.append("containment_hard_stop")

    # ── Depth-adjusted capacity score ────────────────────────────────────────
    # Deep formations (>4000 m) receive an injectivity adjustment but capacity
    # is unaffected by depth directly — logged for transparency.
    if formation.depth_m is not None:
        depth_score = piecewise_score(formation.depth_m, t["depth"])
        trace.append(
            f"Depth suitability: {formation.depth_m:.0f} m → depth score {depth_score:.1f}"
        )
    else:
        depth_score = depth_info_score
        trace.append(
            f"Depth: not available → depth score {depth_info_score:.1f} "
            "(informational, not weighted)"
        )

    # ── Raw composite ─────────────────────────────────────────────────────────
    raw_score = round(
        w_cap * capacity.composite + w_inj * injectivity.composite + w_cont * containment.composite,
        2,
    )
    trace.append(
        f"Raw composite = {w_cap:.2f}×{capacity.composite:.1f} + "
        f"{w_inj:.2f}×{injectivity.composite:.1f} + "
        f"{w_cont:.2f}×{containment.composite:.1f} = {raw_score:.1f}"
    )

    if hard_stops:
        raw_score = 0.0
        trace.append("Raw score overridden to 0.0 due to hard-stop criteria.")

    # ── Data confidence penalty ───────────────────────────────────────────────
    data_conf = score_data_confidence(formation, cfg)
    adjusted_score = round(raw_score * data_conf.confidence_factor, 2)
    trace.append(
        f"Adjusted score = {raw_score:.1f} × {data_conf.confidence_factor:.4f} "
        f"= {adjusted_score:.1f}"
    )

    return raw_score, adjusted_score, hard_stops, trace
