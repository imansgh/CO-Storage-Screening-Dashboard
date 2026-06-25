"""Injectivity scoring engine.

Evaluates the ease and rate at which CO₂ can be injected based on:
  - Permeability (governs injectivity index and well deliverability)
  - Pressure margin (ratio of available injection pressure window)
  - Temperature suitability (CO₂ phase behaviour at reservoir conditions)

Pressure margin is derived from reservoir pressure and depth using a
conservative fracture-pressure gradient. All thresholds are in thresholds.yaml.

CO₂ supercritical conditions: Tc = 31.1°C, Pc = 7.38 MPa.
Practical minimum injection temperature: 35°C to ensure dense-phase CO₂.
"""

from __future__ import annotations

from cssd.config.loader import ConfigLoader, load_config, piecewise_score
from cssd.models.formation import FormationData
from cssd.models.scores import InjectivityScore

__all__ = ["score_injectivity"]

_NEUTRAL_SCORE = 25.0

# Conservative fracture pressure gradient: 0.0181 MPa/m (15 ppg EMW equivalent).
# Actual gradient is basin-specific; this is a lower-bound conservative estimate
# for screening purposes (NETL BP-Storage Section 3).
_FRACTURE_GRADIENT_MPA_PER_M = 0.0181


def score_injectivity(
    formation: FormationData,
    config: ConfigLoader | None = None,
) -> InjectivityScore:
    """Compute the injectivity component score for a formation.

    Args:
        formation: Validated formation input data.
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        :class:`InjectivityScore` with sub-scores, composite, and trace.
    """
    cfg = config or load_config()
    t = cfg.thresholds
    w = cfg.weights

    sub_w = w["injectivity_sub_weights"]
    w_perm: float = float(sub_w["permeability"])
    w_press: float = float(sub_w["pressure_margin"])
    w_temp: float = float(sub_w["temperature_suitability"])

    trace: list[str] = []

    # ── Permeability sub-score ────────────────────────────────────────────────
    if formation.permeability_md is not None:
        perm_score = piecewise_score(formation.permeability_md, t["permeability"])
        trace.append(
            f"Permeability: {formation.permeability_md:.2f} mD → sub-score {perm_score:.1f} "
            f"(weight {w_perm:.2f})"
        )
    else:
        perm_score = _NEUTRAL_SCORE
        trace.append(
            f"Permeability: not available → neutral sub-score {_NEUTRAL_SCORE:.1f} "
            f"(weight {w_perm:.2f})"
        )

    # ── Pressure margin sub-score ─────────────────────────────────────────────
    press_score, press_trace = _score_pressure_margin(formation, t)
    trace.extend(press_trace)
    trace.append(f"Pressure margin sub-score: {press_score:.1f} (weight {w_press:.2f})")

    # ── Temperature sub-score ─────────────────────────────────────────────────
    if formation.temperature_c is not None:
        temp_score = _score_temperature(formation.temperature_c, t)
        trace.append(
            f"Temperature: {formation.temperature_c:.1f}°C → sub-score {temp_score:.1f} "
            f"(weight {w_temp:.2f})"
        )
    else:
        temp_score = _NEUTRAL_SCORE
        trace.append(
            f"Temperature: not available → neutral sub-score {_NEUTRAL_SCORE:.1f} "
            f"(weight {w_temp:.2f})"
        )

    # ── Weighted composite ────────────────────────────────────────────────────
    composite = round(
        w_perm * perm_score + w_press * press_score + w_temp * temp_score,
        2,
    )
    trace.append(
        f"Injectivity composite = "
        f"{w_perm:.2f}×{perm_score:.1f} + {w_press:.2f}×{press_score:.1f} + "
        f"{w_temp:.2f}×{temp_score:.1f} = {composite:.1f}"
    )

    return InjectivityScore(
        permeability_score=round(perm_score, 2),
        pressure_margin_score=round(press_score, 2),
        temperature_score=round(temp_score, 2),
        composite=composite,
        trace=trace,
    )


def _score_pressure_margin(
    formation: FormationData,
    t: dict[str, object],
) -> tuple[float, list[str]]:
    """Derive and score the injection pressure margin.

    Pressure margin = (P_fracture - P_reservoir) / P_fracture.
    Returns (score, trace_lines).
    """
    trace: list[str] = []
    t_dict = t  # type: ignore[assignment]

    if formation.depth_m is None or formation.pressure_mpa is None:
        trace.append("Pressure margin: depth or pressure not available → neutral score.")
        return _NEUTRAL_SCORE, trace

    p_fracture = formation.depth_m * _FRACTURE_GRADIENT_MPA_PER_M
    margin = (p_fracture - formation.pressure_mpa) / p_fracture if p_fracture > 0 else 0.0
    margin = max(0.0, min(1.0, margin))

    trace.append(
        f"Pressure margin: P_fracture = {formation.depth_m:.0f} m × "
        f"{_FRACTURE_GRADIENT_MPA_PER_M} MPa/m = {p_fracture:.2f} MPa"
    )
    trace.append(
        f"  P_reservoir = {formation.pressure_mpa:.2f} MPa → "
        f"margin = ({p_fracture:.2f} - {formation.pressure_mpa:.2f}) / {p_fracture:.2f} = {margin:.3f}"
    )

    score = piecewise_score(margin, t_dict["pressure_margin"])  # type: ignore[arg-type]
    return score, trace


def _score_temperature(temp_c: float, t: dict[str, object]) -> float:
    """Score reservoir temperature with high-temperature penalty."""
    t_dict = t  # type: ignore[assignment]
    temp_cfg = t_dict["temperature_suitability"]  # type: ignore[index]
    bp = temp_cfg["breakpoints"]  # type: ignore[index]
    sc = temp_cfg["scores"]  # type: ignore[index]

    high_temp_min = float(bp["high_temp_penalty_min"])
    if temp_c >= high_temp_min:
        return float(sc["high_temp_penalty"])

    return piecewise_score(temp_c, temp_cfg)  # type: ignore[arg-type]
