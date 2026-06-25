"""Deterministic uncertainty propagation and sensitivity analysis.

Public API:
    * :func:`monte_carlo_assessment` — Monte Carlo propagation of input
      uncertainty through the screening pipeline.
    * :func:`sensitivity_oat` — one-at-a-time local sensitivity ranking.
    * :class:`ParameterUncertainty`, :class:`MonteCarloResult`,
      :class:`SensitivityResult`, :class:`Distribution` — data contracts.
"""

from __future__ import annotations

from cssd.uncertainty.engine import (
    FIELD_BOUNDS,
    monte_carlo_assessment,
    sensitivity_oat,
)
from cssd.uncertainty.models import (
    Distribution,
    MonteCarloResult,
    ParameterUncertainty,
    SensitivityResult,
)

__all__ = [
    "monte_carlo_assessment",
    "sensitivity_oat",
    "FIELD_BOUNDS",
    "Distribution",
    "MonteCarloResult",
    "ParameterUncertainty",
    "SensitivityResult",
]
