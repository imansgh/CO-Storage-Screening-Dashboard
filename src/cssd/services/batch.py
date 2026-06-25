"""Batch assessment service.

Runs the screening pipeline over a list of formations and returns the
results sorted by adjusted score (highest first). Each assessment is
independent and deterministic.
"""

from __future__ import annotations

from cssd.config.loader import ConfigLoader, load_config
from cssd.models.assessment import StorageAssessment
from cssd.models.formation import FormationData
from cssd.services.pipeline import run_assessment

__all__ = ["run_batch_assessment"]


def run_batch_assessment(
    formations: list[FormationData],
    config: ConfigLoader | None = None,
) -> list[StorageAssessment]:
    """Screen a portfolio of formations and rank by adjusted score.

    Args:
        formations: List of validated formation inputs.
        config: Optional pre-loaded config (defaults to package config).

    Returns:
        List of :class:`StorageAssessment` sorted by adjusted_score descending.

    """
    cfg = config or load_config()
    results = [run_assessment(f, cfg) for f in formations]
    return sorted(results, key=lambda a: a.adjusted_score, reverse=True)
