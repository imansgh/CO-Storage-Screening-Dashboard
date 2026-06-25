# Methodology

## Overview

The CO₂ Storage Screening Dashboard implements a **four-component scoring framework** that evaluates candidate geological formations against published engineering criteria for CO₂ storage suitability. The framework is explicitly designed as a **preliminary screening tool**, not a reservoir simulator or regulatory compliance instrument.

---

## Scoring Architecture

The composite suitability score is a weighted linear combination of three primary components, adjusted by a data-confidence penalty:

```
adjusted_score = raw_score × confidence_factor

raw_score = w_capacity × capacity_score
          + w_injectivity × injectivity_score
          + w_containment × containment_score
```

Default weights (configurable in `weights.yaml`):

| Component | Default Weight | Rationale |
|---|---|---|
| Storage Capacity | 0.30 | Determines volume available for CO₂ |
| Injectivity | 0.30 | Governs operational feasibility |
| Containment Security | 0.40 | Critical for permanence; gating factor |

Containment security receives the highest weight because a failed seal renders all other attributes irrelevant. This is consistent with the risk hierarchy in ISO 27914:2017 and NETL Best Practices Manuals.

---

## Component 1: Storage Capacity

Storage capacity is evaluated as a proxy for the net pore volume available for CO₂ occupancy. No volumetric calculation is performed; the score represents a relative suitability index.

**Sub-parameters:**

| Sub-parameter | Weight | Physical Basis |
|---|---|---|
| Effective porosity | 0.45 | Void space fraction; directly proportional to storage volume |
| Net reservoir thickness | 0.40 | Vertical extent of injectable column |
| Areal extent proxy | 0.15 | Reservoir type × structural setting multiplier |

The **areal extent proxy** is a categorical assignment based on reservoir type (e.g., saline aquifer = 100, coal seam = 40) multiplied by a structural setting factor (e.g., anticline = 1.0, open aquifer = 0.70). This approach acknowledges that precise areal extent typically requires seismic interpretation beyond the scope of preliminary screening.

---

## Component 2: Injectivity

Injectivity determines whether CO₂ can be injected at commercially viable rates without exceeding formation integrity limits.

**Sub-parameters:**

| Sub-parameter | Weight | Physical Basis |
|---|---|---|
| Permeability | 0.55 | Primary control on injectivity index |
| Pressure margin | 0.25 | Available injection window below fracture pressure |
| Temperature suitability | 0.20 | CO₂ phase behaviour at reservoir conditions |

**Pressure margin** is computed from the reservoir pressure and depth using a conservative fracture gradient of 0.0181 MPa/m (equivalent to 15 ppg EMW). The margin is defined as:

```
margin = (P_fracture - P_reservoir) / P_fracture
```

**Temperature suitability** accounts for CO₂ supercritical conditions. The critical point of CO₂ is Tc = 31.1°C, Pc = 7.38 MPa. Practical injection requires ≥ 35°C at depth to maintain dense-phase CO₂. Formations above 130°C receive a reduced score due to material compatibility concerns with injection equipment.

---

## Component 3: Containment Security

Containment security evaluates the likelihood that injected CO₂ will remain within the defined storage complex over the required containment period.

**Sub-parameters:**

| Sub-parameter | Weight | Physical Basis |
|---|---|---|
| Caprock quality | 0.35 | Primary seal competence and integrity |
| Caprock thickness | 0.25 | Seal robustness under pressure perturbation |
| Fault proximity | 0.25 | Risk of fault reactivation as leakage pathway |
| Legacy well density | 0.15 | Penetration-driven preferential leakage risk |

**Hard-stop criteria** are enforced within the containment engine and override the composite score to zero when triggered:
- Caprock quality = 'poor' AND thickness < 10 m
- Distance to mapped faults < 200 m

---

## Component 4: Data Confidence

Data confidence is not a scoring component in the additive sense. It is applied as a **multiplicative penalty factor** (0–1) to the raw composite score.

The penalty function is piecewise linear:

| Confidence band | Parameter coverage | Penalty factor |
|---|---|---|
| High | ≥ 85% | 1.00 (no penalty) |
| Medium | 60–84% | 0.85–1.00 (linear ramp) |
| Low | 40–59% | 0.65–0.85 (linear ramp) |
| Very Low | < 40% | 0.40 (floor) |

This approach ensures that assessments with sparse data are systematically down-rated relative to well-constrained assessments, discouraging false confidence.

---

## Scoring Functions

Each continuous parameter is mapped to a [0, 100] sub-score via **piecewise linear interpolation** between four breakpoints:

```
unsuitable_max → poor_max → fair_max → good_max
     0              20-30    50-60      75-100
```

Parameters where lower values are better (legacy well density, fault proximity relative to a risk-scored formulation in older implementations) use an inverted mapping.

All breakpoints are externalized in `thresholds.yaml`.

---

## Hard-Stop Criteria

Hard stops represent conditions where storage is considered physically or technically not viable under current engineering understanding. They are evaluated independently of scores and override the composite to zero:

| Criterion | Threshold | Rationale |
|---|---|---|
| Depth below minimum | < 800 m | CO₂ subcritical: no dense-phase conditions |
| Negligible porosity | < 3% | Insufficient pore volume for practical injection |
| Negligible permeability | < 0.5 mD | Effectively impermeable to CO₂ injection |
| Poor caprock + thin seal | quality=poor AND thickness < 10 m | Unacceptable containment risk |
| Fault too close | < 200 m | Structural integrity not confirmed |

Hard stops are documented in `recommendation_policy.yaml`.

---

## Recommendation Mapping

The recommendation engine maps (score, category, confidence, hard-stops) to one of five decisions:

| Decision | Trigger Conditions |
|---|---|
| Suitable | Excellent or Good, score ≥ 65, ≥ medium confidence, no hard stops |
| Suitable with caution | Any positive category, score ≥ 50, no hard stops |
| Additional characterisation required | Moderate, score ≥ 35 |
| Further study required | Marginal, score ≥ 15 |
| Not recommended | Any hard stop, or Unsuitable category |

All decision text, required actions, and caution notes are sourced from `recommendation_policy.yaml`.
