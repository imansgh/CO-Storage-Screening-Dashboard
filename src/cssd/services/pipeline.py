"""Main assessment pipeline.

Orchestrates the four scoring engines and the recommendation engine to
produce a complete :class:`StorageAssessment` from a :class:`FormationData`.

Pipeline order:
  1. Capacity engine
  2. Injectivity engine
  3. Containment engine
  4. Risk engine  (aggregates, applies confidence penalty, checks hard stops)
  5. Recommendation engine

All intermediate objects are frozen Pydantic models; the pipeline is
therefore deterministic and pure given the same inputs and config.
"""

from __future__ import annotations

from datetime import UTC, datetime

from cssd.capacity_engine import score_capacity
from cssd.config.loader import ConfigLoader, load_config
from cssd.containment_engine import score_containment
from cssd.injectivity_engine import score_injectivity
from cssd.models.assessment import StorageAssessment
from cssd.models.formation import FormationData
from cssd.recommendation_engine.engine import categorise, recommend
from cssd.risk_engine.engine import score_data_confidence, score_risk

__all__ = ["run_assessment"]


def run_assessment(
    formation: FormationData,
    config: ConfigLoader | None = None,
    assessed_at: datetime | None = None,
) -> StorageAssessment:
    """Run the full CO₂ storage screening pipeline for one formation.

    Args:
        formation: Validated formation input data.
        config: Optional pre-loaded config (defaults to package config).
        assessed_at: Optional timestamp override (UTC). Defaults to now.

    Returns:
        A complete, immutable :class:`StorageAssessment`.
    """
    cfg = config or load_config()
    timestamp = assessed_at or datetime.now(UTC)

    # Stage 1: Component scoring
    capacity = score_capacity(formation, cfg)
    injectivity = score_injectivity(formation, cfg)
    containment = score_containment(formation, cfg)

    # Stage 2: Risk aggregation and confidence penalty
    raw_score, adjusted_score, hard_stops, risk_trace = score_risk(
        formation, capacity, injectivity, containment, cfg
    )

    # Stage 3: Data confidence
    data_confidence = score_data_confidence(formation, cfg)

    # Stage 4: Category
    category = categorise(adjusted_score, cfg)

    # Stage 5: Recommendation
    decision, explanation, required_actions, caution_notes, limiting_factors = recommend(
        adjusted_score=adjusted_score,
        category=category,
        data_confidence=data_confidence,
        capacity=capacity,
        injectivity=injectivity,
        containment=containment,
        hard_stops=hard_stops,
        config=cfg,
    )

    # Stage 6: Assemble full calculation trace
    full_trace = (
        [f"=== Capacity Engine ==="]
        + capacity.trace
        + [f"=== Injectivity Engine ==="]
        + injectivity.trace
        + [f"=== Containment Engine ==="]
        + containment.trace
        + [f"=== Risk Engine ==="]
        + risk_trace
        + [f"=== Data Confidence ==="]
        + data_confidence.trace
    )

    return StorageAssessment(
        formation_id=formation.formation_id,
        formation_name=formation.name,
        assessed_at=timestamp,
        raw_score=raw_score,
        adjusted_score=adjusted_score,
        category=category,
        recommendation=decision,
        confidence_level=data_confidence.confidence_level,  # type: ignore[arg-type]
        explanation=explanation,
        required_actions=required_actions,
        caution_notes=caution_notes,
        dominant_limiting_factors=limiting_factors,
        hard_stops_triggered=hard_stops,
        capacity=capacity,
        injectivity=injectivity,
        containment=containment,
        data_confidence=data_confidence,
        calculation_trace=full_trace,
    )
