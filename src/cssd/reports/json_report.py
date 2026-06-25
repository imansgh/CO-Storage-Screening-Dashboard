"""JSON report generator.

Serialises a StorageAssessment to a structured JSON string suitable for
archiving, API responses, or downstream processing.
"""

from __future__ import annotations

import json

from cssd.models.assessment import StorageAssessment

__all__ = ["build_json"]


def build_json(assessment: StorageAssessment, *, indent: int = 2) -> bytes:
    """Serialise an assessment to JSON bytes.

    Args:
        assessment: Completed storage assessment.
        indent: JSON indentation level.

    Returns:
        UTF-8 encoded JSON bytes.

    """
    data = assessment.model_dump(mode="json")
    return json.dumps(data, indent=indent, ensure_ascii=False, default=str).encode("utf-8")
