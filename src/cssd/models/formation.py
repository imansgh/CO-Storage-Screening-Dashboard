"""Immutable input data contract for a candidate CO₂ storage formation.

All parameters are optional except formation_id and name: missing values
represent genuine data gaps and are factored into the data-confidence score.
Physical constraints are validated at construction time so that downstream
engines never receive nonsensical inputs.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cssd.models.enums import CaprockQuality, ReservoirType, StructuralSetting


class FormationData(BaseModel):
    """Screening inputs for a single candidate geological formation.

    Attributes:
        formation_id: Unique identifier (alphanumeric, used in reports).
        name: Human-readable formation name.
        depth_m: Formation top depth, metres below surface (positive = deeper).
        pressure_mpa: Reservoir pressure at formation top, MPa.
        temperature_c: Reservoir temperature at formation top, deg C.
        porosity: Effective porosity, dimensionless fraction (0–1).
        permeability_md: Effective horizontal permeability, millidarcies.
        net_thickness_m: Net reservoir thickness, metres.
        salinity_g_per_l: Formation water salinity, g/L (affects CO2 solubility).
        caprock_quality: Qualitative caprock integrity rating.
        caprock_thickness_m: Caprock thickness, metres.
        reservoir_type: Geological reservoir type.
        structural_setting: Structural trapping configuration.
        distance_to_faults_km: Minimum distance to mapped faults, km.
        legacy_well_density_per_km2: Legacy well count per km² of storage complex.
        data_quality_notes: Free-text notes on data provenance and limitations.

    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    formation_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_\-]+$")
    name: str = Field(..., min_length=1, max_length=128)

    # Depth and thermodynamic state
    depth_m: float | None = Field(default=None, gt=0.0, le=10_000.0)
    pressure_mpa: float | None = Field(default=None, gt=0.0, le=200.0)
    temperature_c: float | None = Field(default=None, gt=-10.0, le=300.0)

    # Reservoir storage quality
    porosity: float | None = Field(default=None, ge=0.0, le=0.60)
    permeability_md: float | None = Field(default=None, ge=0.0, le=50_000.0)
    net_thickness_m: float | None = Field(default=None, gt=0.0, le=2_000.0)
    salinity_g_per_l: float | None = Field(default=None, ge=0.0, le=400.0)

    # Containment
    caprock_quality: CaprockQuality | None = Field(default=None)
    caprock_thickness_m: float | None = Field(default=None, gt=0.0, le=2_000.0)

    # Geological classification
    reservoir_type: ReservoirType | None = Field(default=None)
    structural_setting: StructuralSetting | None = Field(default=None)

    # Risk indicators
    distance_to_faults_km: float | None = Field(default=None, ge=0.0, le=200.0)
    legacy_well_density_per_km2: float | None = Field(default=None, ge=0.0, le=50.0)

    # Metadata
    data_quality_notes: str = Field(default="", max_length=1_000)

    @model_validator(mode="after")
    def _check_pressure_depth_consistency(self) -> FormationData:
        """Verify hydrostatic pressure consistency when both values are present."""
        if self.depth_m is not None and self.pressure_mpa is not None:
            # Hydrostatic gradient ≈ 0.00981 MPa/m (fresh water); allow ±50% margin
            # for overpressured or underpressured systems.
            hydrostatic = self.depth_m * 0.00981
            if not (0.50 * hydrostatic <= self.pressure_mpa <= 2.5 * hydrostatic):
                raise ValueError(
                    f"Pressure {self.pressure_mpa:.2f} MPa is inconsistent with "
                    f"depth {self.depth_m:.0f} m (hydrostatic ≈ {hydrostatic:.2f} MPa). "
                    "Check units and values."
                )
        return self

    @property
    def available_parameters(self) -> list[str]:
        """Return names of parameters that are not None."""
        screened = [
            "depth_m",
            "pressure_mpa",
            "temperature_c",
            "porosity",
            "permeability_md",
            "net_thickness_m",
            "salinity_g_per_l",
            "caprock_quality",
            "caprock_thickness_m",
            "reservoir_type",
            "structural_setting",
            "distance_to_faults_km",
            "legacy_well_density_per_km2",
        ]
        return [p for p in screened if getattr(self, p) is not None]

    @property
    def missing_parameters(self) -> list[str]:
        """Return names of parameters that are None (data gaps)."""
        screened = [
            "depth_m",
            "pressure_mpa",
            "temperature_c",
            "porosity",
            "permeability_md",
            "net_thickness_m",
            "salinity_g_per_l",
            "caprock_quality",
            "caprock_thickness_m",
            "reservoir_type",
            "structural_setting",
            "distance_to_faults_km",
            "legacy_well_density_per_km2",
        ]
        return [p for p in screened if getattr(self, p) is None]
