"""Tests for the cssd command-line interface."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cssd.cli import main
from cssd.models.formation import FormationData


def _write_json(tmp_path: Path, name: str, payload: object) -> str:
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


def test_assess_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], excellent_formation: FormationData
) -> None:
    """assess prints a text summary and exits 0."""
    src = _write_json(tmp_path, "f.json", excellent_formation.model_dump(mode="json"))
    assert main(["assess", src]) == 0
    out = capsys.readouterr().out
    assert "EXCEL-001" in out
    assert "Category" in out


def test_assess_json_report(tmp_path: Path, excellent_formation: FormationData) -> None:
    """assess --format json writes a valid JSON report to a file."""
    src = _write_json(tmp_path, "f.json", excellent_formation.model_dump(mode="json"))
    out = tmp_path / "report.json"
    assert main(["assess", src, "--format", "json", "-o", str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["formation_id"] == "EXCEL-001"


def test_batch_ranking(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    excellent_formation: FormationData,
    moderate_formation: FormationData,
) -> None:
    """batch ranks formations highest score first."""
    payload = [
        moderate_formation.model_dump(mode="json"),
        excellent_formation.model_dump(mode="json"),
    ]
    src = _write_json(tmp_path, "b.json", payload)
    assert main(["batch", src]) == 0
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.strip()]
    # Excellent must rank above Moderate.
    assert lines[0].index("EXCEL-001") > 0
    assert "EXCEL-001" in lines[0]


def test_config_summary(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """config prints the component weights."""
    assert main(["config"]) == 0
    out = capsys.readouterr().out
    assert "containment_security" in out


def test_assess_wrong_shape(tmp_path: Path) -> None:
    """assess rejects a JSON array with exit code 2."""
    src = _write_json(tmp_path, "arr.json", [{"formation_id": "X", "name": "x"}])
    assert main(["assess", src]) == 2


def test_assess_invalid_formation(tmp_path: Path) -> None:
    """assess returns 1 on a validation error."""
    src = _write_json(tmp_path, "bad.json", {"formation_id": "bad@id", "name": "x"})
    assert main(["assess", src]) == 1


def test_missing_file() -> None:
    """A missing input file returns exit code 1."""
    assert main(["assess", "does-not-exist.json"]) == 1
