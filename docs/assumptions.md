# Assumptions

This document lists every engineering assumption embedded in the screening framework. All numeric values are configurable via the YAML files referenced below.

---

## Thermodynamic Assumptions

| Assumption | Value | Basis | Config file |
|---|---|---|---|
| CO₂ critical temperature | 31.1°C | Physical constant | Hard-coded in engine comments |
| CO₂ critical pressure | 7.38 MPa | Physical constant | Hard-coded in engine comments |
| Minimum injection temperature | 35°C | Dense-phase threshold for practical injection | `thresholds.yaml` |
| High-temperature penalty threshold | 130°C | Material compatibility concerns | `thresholds.yaml` |
| Minimum depth for supercritical CO₂ | 800 m | Widely accepted screening threshold (IPCC SRCCS Ch.5) | `thresholds.yaml` / `recommendation_policy.yaml` |

---

## Fracture Pressure Assumption

The pressure margin calculation uses a single conservative fracture pressure gradient:

> **0.0181 MPa/m** (equivalent to 15 ppg equivalent mud weight)

This is a lower-bound conservative estimate applicable to many sedimentary basins. The actual fracture gradient is lithology-specific, stress-regime-dependent, and should be derived from LOT/XLOT or minifrac data in any serious characterisation programme. This screening value is intentionally conservative to avoid false-positive assessments in underpressured or tectonically active settings.

---

## Porosity Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Unsuitable threshold | < 3% | Insufficient pore volume for meaningful CO₂ volumes |
| Good threshold | > 22% | Representative of high-quality saline aquifer storage |
| Maximum expected porosity | 50% (validation cap) | Physical upper limit for clastic formations |

---

## Permeability Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Hard-stop threshold | < 0.5 mD | Below this, CO₂ injection at commercial rates is impractical without hydraulic stimulation |
| Good threshold | > 100 mD | Representative of high-injectivity storage horizons |

Permeability is treated as **effective horizontal permeability** for CO₂. Vertical permeability and relative permeability effects are not explicitly modelled.

---

## Caprock Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Minimum seal thickness for hard stop | 10 m (with poor quality) | DNV GL CCS guidelines |
| Good caprock thickness | > 100 m | Conservative seal robustness |

Caprock quality is assessed categorically (excellent / good / moderate / poor / unknown) and must be assigned by a qualified geologist or engineer based on core descriptions, log analysis, and well test data. The framework cannot infer caprock quality from numeric inputs.

---

## Fault Proximity Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Hard-stop distance | < 200 m | Fault reactivation within injection pressure radius |
| Good distance | > 3 km | Conservative buffer for screening purposes |

Fault proximity uses the minimum distance to **mapped** faults. Unmapped or blind faults are not captured. This is a known limitation of the screening approach (see `limitations.md`).

---

## Legacy Well Density Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Excellent threshold | < 0.05 wells/km² | Very low penetration density |
| Hard-stop consideration | > 1.0 wells/km² requires individual well assessment | IEAGHG 2011/06 |

Each legacy well penetrating the caprock is a potential preferential leakage pathway. The density metric is a proxy; each well should be individually assessed for plug integrity before injection commences.

---

## Data Confidence Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Total scored parameters | 13 | See `weights.yaml` data_confidence_sub_weights |
| High confidence threshold | ≥ 85% available (≥ 11 of 13) | Allows one or two minor gaps |
| Very low confidence floor factor | 0.40 | Prevents extreme score inflation with sparse data |

The confidence penalty is applied uniformly regardless of which parameters are missing. A missing permeability value has a larger actual impact on the injectivity score than a missing salinity value, but both reduce the confidence fraction equally. This is a simplification acknowledged by the framework.

---

## Hydrostatic Pressure Consistency Check

Formation pressure is validated against depth using the range:

> **0.50 × hydrostatic ≤ P_reservoir ≤ 2.5 × hydrostatic**

where hydrostatic gradient = 0.00981 MPa/m (fresh water). This wide window accommodates overpressured and underpressured systems but will reject clearly erroneous input values (e.g., 100 MPa at 100 m depth).

---

## Areal Extent Proxy

The areal extent proxy score is derived entirely from categorical inputs (reservoir type and structural setting). It does not use any actual areal measurement. It serves as a **relative ranking input** only. For any formation where the areal extent is known from seismic interpretation, this sub-score should be overridden by a direct measurement.
