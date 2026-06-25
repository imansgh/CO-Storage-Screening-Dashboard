"""Recommendation engine for CO₂ storage screening.

Translates numeric scores and category into an actionable decision with
a full explanation string, required actions, and caution notes.

Decision logic:
1. If any hard stop is triggered → "Not recommended" (overrides all other rules).
2. If adjusted_score < 15 → "Not recommended".
3. Otherwise, the first matching rule in recommendation_policy.yaml is applied.

All decision text is sourced from recommendation_policy.yaml; no strings
are hard-coded here.
"""

from __future__ import annotations

from typing import Any

from cssd.config.loader import ConfigLoader, load_config
from cssd.models.enums import (
    ConfidenceLevel,
    RecommendationDecision,
    SuitabilityCategory,
)
from cssd.models.scores import (
    CapacityScore,
    ContainmentScore,
    DataConfidenceScore,
    InjectivityScore,
)

__all__ = ["recommend", "categorise"]

_SCORE_CATEGORY_ORDER = [
    SuitabilityCategory.EXCELLENT,
    SuitabilityCategory.GOOD,
    SuitabilityCategory.MODERATE,
    SuitabilityCategory.MARGINAL,
    SuitabilityCategory.UNSUITABLE,
]

_CONFIDENCE_ORDER = {
    ConfidenceLevel.HIGH: 3,
    ConfidenceLevel.MEDIUM: 2,
    ConfidenceLevel.LOW: 1,
    ConfidenceLevel.VERY_LOW: 0,
}

_CONFIDENCE_LABEL_TO_ENUM = {
    "High": ConfidenceLevel.HIGH,
    "Medium": ConfidenceLevel.MEDIUM,
    "Low": ConfidenceLevel.LOW,
    "Very Low": ConfidenceLevel.VERY_LOW,
}


def categorise(adjusted_score: float, config: ConfigLoader | None = None) -> SuitabilityCategory:
    """Map an adjusted composite score to a suitability category.

    Args:
        adjusted_score: Composite score after data-confidence penalty (0–100).
        config: Optional pre-loaded config.

    Returns:
        The matching :class:`SuitabilityCategory`.

    """
    cfg = config or load_config()
    cats = cfg.thresholds["suitability_categories"]

    if adjusted_score >= float(cats["excellent"]["min_score"]):
        return SuitabilityCategory.EXCELLENT
    if adjusted_score >= float(cats["good"]["min_score"]):
        return SuitabilityCategory.GOOD
    if adjusted_score >= float(cats["moderate"]["min_score"]):
        return SuitabilityCategory.MODERATE
    if adjusted_score >= float(cats["marginal"]["min_score"]):
        return SuitabilityCategory.MARGINAL
    return SuitabilityCategory.UNSUITABLE


def recommend(
    adjusted_score: float,
    category: SuitabilityCategory,
    data_confidence: DataConfidenceScore,
    capacity: CapacityScore,
    injectivity: InjectivityScore,
    containment: ContainmentScore,
    hard_stops: list[str],
    config: ConfigLoader | None = None,
) -> tuple[
    RecommendationDecision,
    str,
    list[str],
    list[str],
    list[str],
]:
    """Generate a recommendation from score, category, and risk context.

    Args:
        adjusted_score: Final adjusted composite score (0–100).
        category: Suitability category.
        data_confidence: Data confidence assessment.
        capacity: Capacity component score.
        injectivity: Injectivity component score.
        containment: Containment component score.
        hard_stops: List of hard-stop criterion names triggered.
        config: Optional pre-loaded config.

    Returns:
        Tuple of (decision, explanation, required_actions, caution_notes,
        dominant_limiting_factors).

    """
    cfg = config or load_config()
    policy = cfg.policy

    limiting_threshold = float(policy["limiting_factor_threshold"]["below_score"])
    max_limiting = int(policy["limiting_factor_threshold"]["max_reported"])

    # ── Dominant limiting factors ─────────────────────────────────────────────
    sub_scores = {
        "Storage Capacity": capacity.composite,
        "Injectivity": injectivity.composite,
        "Containment Security": containment.composite,
        "Porosity": capacity.porosity_score,
        "Net Thickness": capacity.net_thickness_score,
        "Permeability": injectivity.permeability_score,
        "Pressure Margin": injectivity.pressure_margin_score,
        "Caprock Quality": containment.caprock_quality_score,
        "Fault Proximity": containment.fault_proximity_score,
    }
    limiting = sorted(
        [name for name, score in sub_scores.items() if score < limiting_threshold],
        key=lambda n: sub_scores[n],
    )[:max_limiting]

    # ── Hard-stop override ────────────────────────────────────────────────────
    if hard_stops:
        rule = _find_rule("Not recommended", policy["recommendations"])
        return (
            RecommendationDecision.NOT_RECOMMENDED,
            rule["explanation"].strip(),
            rule["required_actions"],
            rule["caution_notes"],
            limiting,
        )

    # ── Rule matching ─────────────────────────────────────────────────────────
    conf_enum = _confidence_from_label(data_confidence.confidence_level)
    conf_rank = _CONFIDENCE_ORDER[conf_enum]

    for rule in policy["recommendations"]:
        decision_str: str = rule["decision"]
        trigger: dict[str, Any] = rule["trigger"]

        # Category match
        if category.value not in trigger["category"]:
            continue

        # Minimum score
        if adjusted_score < float(trigger["min_adjusted_score"]):
            continue

        # Minimum confidence (if not "any")
        min_conf_str: str = trigger.get("min_confidence", "any")
        if min_conf_str != "any":
            min_conf_enum = _CONFIDENCE_LABEL_TO_ENUM.get(_title_case_conf(min_conf_str))
            min_conf_rank = _CONFIDENCE_ORDER[min_conf_enum] if min_conf_enum is not None else 0
            if conf_rank < min_conf_rank:
                continue

        return (
            RecommendationDecision(decision_str),
            rule["explanation"].strip(),
            rule["required_actions"],
            rule["caution_notes"],
            limiting,
        )

    # Fallback: not recommended
    rule = _find_rule("Not recommended", policy["recommendations"])
    return (
        RecommendationDecision.NOT_RECOMMENDED,
        rule["explanation"].strip(),
        rule["required_actions"],
        rule["caution_notes"],
        limiting,
    )


def _find_rule(decision: str, rules: list[dict[str, Any]]) -> dict[str, Any]:
    for rule in rules:
        if rule["decision"] == decision:
            return rule
    raise KeyError(f"Rule not found: {decision}")


def _confidence_from_label(label: str) -> ConfidenceLevel:
    for key, enum in _CONFIDENCE_LABEL_TO_ENUM.items():
        if label.startswith(key):
            return enum
    return ConfidenceLevel.VERY_LOW


def _title_case_conf(conf_str: str) -> str:
    mapping = {
        "high": "High",
        "medium": "Medium",
        "low": "Low",
        "very_low": "Very Low",
        "any": "any",
    }
    return mapping.get(conf_str.lower(), conf_str)
