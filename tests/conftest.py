"""Shared pytest fixtures for the CSSD test suite."""

from __future__ import annotations

import pytest

from cssd.models.enums import CaprockQuality, ReservoirType, StructuralSetting
from cssd.models.formation import FormationData


@pytest.fixture
def excellent_formation() -> FormationData:
    """A high-quality formation that should score Excellent."""
    return FormationData(
        formation_id="EXCEL-001",
        name="Excellent Saline Aquifer",
        depth_m=2000.0,
        pressure_mpa=20.0,
        temperature_c=72.0,
        porosity=0.25,
        permeability_md=200.0,
        net_thickness_m=120.0,
        salinity_g_per_l=180.0,
        caprock_quality=CaprockQuality.EXCELLENT,
        caprock_thickness_m=150.0,
        reservoir_type=ReservoirType.SALINE_AQUIFER,
        structural_setting=StructuralSetting.ANTICLINE,
        distance_to_faults_km=10.0,
        legacy_well_density_per_km2=0.01,
    )


@pytest.fixture
def unsuitable_formation() -> FormationData:
    """A shallow formation that should trigger depth hard stop."""
    return FormationData(
        formation_id="UNSUIT-001",
        name="Shallow Unsuitable Formation",
        depth_m=500.0,
        pressure_mpa=5.0,
        temperature_c=22.0,
        porosity=0.04,
        permeability_md=0.3,
        net_thickness_m=10.0,
        salinity_g_per_l=10.0,
        caprock_quality=CaprockQuality.POOR,
        caprock_thickness_m=5.0,
        reservoir_type=ReservoirType.SALINE_AQUIFER,
        structural_setting=StructuralSetting.OPEN_AQUIFER,
        distance_to_faults_km=0.1,
        legacy_well_density_per_km2=2.0,
    )


@pytest.fixture
def moderate_formation() -> FormationData:
    """A moderate formation with several parameters in the fair range."""
    return FormationData(
        formation_id="MOD-001",
        name="Moderate Formation",
        depth_m=1200.0,
        pressure_mpa=12.5,
        temperature_c=48.0,
        porosity=0.10,
        permeability_md=12.0,
        net_thickness_m=30.0,
        salinity_g_per_l=80.0,
        caprock_quality=CaprockQuality.MODERATE,
        caprock_thickness_m=30.0,
        reservoir_type=ReservoirType.DEPLETED_OIL_FIELD,
        structural_setting=StructuralSetting.STRATIGRAPHIC_TRAP,
        distance_to_faults_km=1.5,
        legacy_well_density_per_km2=0.3,
    )


@pytest.fixture
def sparse_formation() -> FormationData:
    """A formation with many missing parameters (data confidence test)."""
    return FormationData(
        formation_id="SPARSE-001",
        name="Sparse Data Formation",
        depth_m=1600.0,
        pressure_mpa=16.0,
        temperature_c=58.0,
    )


@pytest.fixture
def depleted_gas_formation() -> FormationData:
    """A good depleted gas field formation."""
    return FormationData(
        formation_id="DEPGAS-001",
        name="Depleted Gas Field Gamma",
        depth_m=2500.0,
        pressure_mpa=24.5,
        temperature_c=82.0,
        porosity=0.16,
        permeability_md=130.0,
        net_thickness_m=55.0,
        salinity_g_per_l=90.0,
        caprock_quality=CaprockQuality.EXCELLENT,
        caprock_thickness_m=110.0,
        reservoir_type=ReservoirType.DEPLETED_GAS_FIELD,
        structural_setting=StructuralSetting.STRUCTURAL_TRAP,
        distance_to_faults_km=3.5,
        legacy_well_density_per_km2=0.12,
    )
