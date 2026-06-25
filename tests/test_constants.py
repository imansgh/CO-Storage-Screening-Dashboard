"""Regression and wiring tests for the externalised engine constants.

``constants.yaml`` was introduced to remove hard-coded numeric literals from
the scoring engines (docs/scientific_review.md, weakness W2). These tests pin
the values so an accidental edit is caught, and confirm that the engines
actually read them (changing the YAML changes the result).
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from cssd.capacity_engine import score_capacity
from cssd.config.loader import CONFIG_DIR, ConfigLoader, load_config
from cssd.containment_engine import score_containment
from cssd.injectivity_engine import score_injectivity
from cssd.models.formation import FormationData
from cssd.risk_engine.engine import score_risk
from cssd.services.pipeline import run_assessment

# The exact values that previously lived as Python literals. Moving them to YAML
# must not change any score, so these are pinned here.
_EXPECTED = {
    ("engine", "neutral_score"): 25.0,
    ("engine", "depth_informational_score"): 50.0,
    ("injectivity", "fracture_gradient_mpa_per_m"): 0.0181,
    ("hard_stops", "depth_min_m"): 800.0,
    ("hard_stops", "porosity_min_fraction"): 0.03,
    ("hard_stops", "permeability_min_md"): 0.5,
    ("hard_stops", "fault_distance_min_km"): 0.2,
    ("hard_stops", "caprock_poor_quality_thickness_max_m"): 10.0,
}


def _config_with_replacement(tmp_path: Path, old: str, new: str) -> ConfigLoader:
    """Copy the packaged config to a temp dir with one constants.yaml edit."""
    dst = tmp_path / "cfg"
    shutil.copytree(CONFIG_DIR, dst)
    path = dst / "constants.yaml"
    text = path.read_text(encoding="utf-8")
    assert old in text, f"sentinel {old!r} not found in constants.yaml"
    path.write_text(text.replace(old, new), encoding="utf-8")
    return ConfigLoader(dst)


@pytest.mark.parametrize(("path", "value"), list(_EXPECTED.items()))
def test_constant_values_pinned(path: tuple[str, str], value: float) -> None:
    section, key = path
    assert float(load_config().constants[section][key]) == pytest.approx(value)


def test_constants_reload_roundtrip() -> None:
    cfg = ConfigLoader()
    _ = cfg.constants
    assert cfg._constants is not None
    cfg.reload()
    assert cfg._constants is None


def test_fracture_gradient_is_actually_used(tmp_path: Path) -> None:
    """A higher fracture gradient must raise the pressure-margin score."""
    # Depth/pressure chosen so the baseline margin sits mid-range (not at the
    # saturated 0/100 anchors), so a gradient change is observable.
    f = FormationData(
        formation_id="PM-001",
        name="Pressure Margin Probe",
        depth_m=1500.0,
        pressure_mpa=22.0,
        permeability_md=50.0,
    )
    baseline = score_injectivity(f)
    assert 0.0 < baseline.pressure_margin_score < 100.0
    cfg = _config_with_replacement(
        tmp_path,
        "fracture_gradient_mpa_per_m: 0.0181",
        "fracture_gradient_mpa_per_m: 0.0362",
    )
    altered = score_injectivity(f, cfg)
    # Higher gradient → larger margin → strictly higher pressure-margin score.
    assert altered.pressure_margin_score > baseline.pressure_margin_score


def test_depth_hard_stop_threshold_is_actually_used(tmp_path: Path) -> None:
    """Raising the depth hard-stop limit disqualifies a formation that passed."""
    f = FormationData(
        formation_id="HS-001",
        name="Depth Probe",
        depth_m=900.0,
        pressure_mpa=9.0,
        porosity=0.20,
        permeability_md=50.0,
        net_thickness_m=50.0,
    )
    assert run_assessment(f).raw_score > 0.0  # 900 m passes the 800 m default

    cfg = _config_with_replacement(tmp_path, "depth_min_m: 800.0", "depth_min_m: 1000.0")
    cap = score_capacity(f, cfg)
    inj = score_injectivity(f, cfg)
    cont = score_containment(f, cfg)
    raw, _adj, stops, _trace = score_risk(f, cap, inj, cont, cfg)
    assert "depth_below_minimum" in stops
    assert raw == 0.0
