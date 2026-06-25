# Limitations

This document describes the known limitations of the CO₂ Storage Screening Dashboard. Users and decision-makers must read and understand these limitations before acting on any output from this tool.

---

## Scope Limitations

### 1. Preliminary Screening Only

This tool is designed for **Phase 1 preliminary screening**. It is not:
- A reservoir simulator
- A volumetric resource estimate
- A regulatory compliance assessment
- A bankable project evaluation
- A substitute for site-specific expert analysis

Positive screening outcomes indicate that further investigation is warranted, not that a site is approved for injection.

### 2. No Spatial Analysis

The framework operates on a single set of scalar parameters per formation. It does not:
- Model spatial variability across the storage complex
- Account for intra-formation heterogeneity (barriers, baffles, compartmentalisation)
- Model CO₂ plume geometry or migration paths
- Assess pressure interference between injection wells

### 3. Single-Phase Screening

CO₂ storage involves multi-phase fluid dynamics (CO₂/brine), geomechanical response, and geochemical reactions. None of these are modelled. The framework uses single-phase proxy metrics only.

---

## Geological Limitations

### 4. Blind and Unmapped Faults

The fault proximity input requires **mapped fault locations**. Blind faults, unmapped fault arrays, and sub-seismic fracture networks are not captured. In structurally complex settings, fault proximity as measured from available maps may significantly underestimate actual leakage risk.

### 5. Caprock Continuity Not Assessed

The framework accepts a single caprock thickness and quality value. It does not assess:
- Lateral continuity of the seal
- Fault-offset of the caprock
- Presence of windows or thinning zones
- Diagenetic alteration of seal properties

### 6. Static Formation Pressure

Pressure inputs represent current or historical static formation pressure. The framework does not model:
- Dynamic pressure evolution during injection
- Pressure build-up and interference
- Caprock integrity at elevated injection pressures

---

## Data Limitations

### 7. Parameter Uncertainty Not Propagated

Each parameter is treated as a single deterministic value. Uncertainty in permeability, porosity, or caprock quality is not propagated through the scoring functions. A Monte Carlo or probabilistic sensitivity analysis would require the user to run multiple assessments with varied inputs. The tornado chart provides a first-order sensitivity analysis only.

### 8. Legacy Well Condition Not Assessed

The legacy well density metric captures penetration count only. It does not assess:
- Well construction standards (vintage, cement integrity, plug quality)
- Well status (active, abandoned, temporarily abandoned)
- Proximity of individual wells to the proposed injection zone

Individual well integrity assessments are required in any serious characterisation programme.

### 9. Salinity Used for Information Only

Salinity is included as an input parameter but does not directly contribute to any scoring sub-component in the current implementation. It is recorded for completeness and may inform CO₂ solubility trapping assessments in future versions.

---

## Methodological Limitations

### 10. Piecewise Linear Scoring Functions

The scoring functions are piecewise linear interpolations between four breakpoints. Real geological relationships are non-linear, multi-parameter, and basin-specific. The chosen breakpoints represent conservative consensus ranges from published literature, but may not be appropriate for:
- Non-standard lithologies (e.g., carbonates, fractured basement)
- Deep overpressured formations
- Formations with very high salinity (> 300 g/L)
- Polar or permafrost settings

### 11. Weights Are Judgment-Based

The component weights (0.40 containment, 0.30 injectivity, 0.30 capacity) represent a defensible engineering judgment, not a statistically derived optimal. Different projects, basins, or regulatory contexts may require different relative weightings. All weights are configurable in `weights.yaml`.

### 12. Categorical Parameters Have Discrete Jumps

Caprock quality, reservoir type, and structural setting produce discrete score jumps rather than continuous functions. A formation on the boundary between "good" and "excellent" caprock receives markedly different scores depending on the assigned category. These categorical boundaries should be documented in engineering reports.

### 13. Hard Stops Are Binary

Hard-stop criteria are applied as binary flags. A formation at 801 m depth receives no depth penalty; a formation at 799 m depth scores zero. This is intentional for screening simplicity but may be overly harsh near boundaries. Engineering judgment should be applied when a formation falls close to a hard-stop threshold.

---

## Regulatory Limitations

### 14. No Regulatory Basis

The framework does not reference or comply with any specific national regulatory framework. Relevant regulations vary by jurisdiction and include but are not limited to:
- EU CCS Directive (2009/31/EC)
- US EPA Underground Injection Control (Class VI wells)
- UK Energy Act 2023 provisions for offshore CO₂ storage
- Australian Offshore Petroleum and Greenhouse Gas Storage Act

Regulatory approval processes require site-specific data and expert engagement well beyond preliminary screening.

---

## Summary of What This Tool Cannot Do

| Capability | Available in this tool |
|---|---|
| Reservoir simulation | No |
| Dynamic pressure modelling | No |
| Volumetric resource estimation | No |
| Multi-phase flow modelling | No |
| Seismic interpretation | No |
| Regulatory compliance assessment | No |
| Individual well integrity assessment | No |
| Geomechanical stability analysis | No |
| Geochemical reaction modelling | No |
| CO₂ migration pathway analysis | No |
| Probabilistic uncertainty quantification | No (first-order sensitivity only) |
