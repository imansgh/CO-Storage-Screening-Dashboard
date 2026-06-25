# Scientific & Engineering Review — CO₂ Storage Screening Dashboard

**Review date:** 2026-06-25
**Scope:** Computational core (`models`, `config`, the five scoring engines,
the assessment pipeline) and the new `uncertainty` module.
**Reviewer role:** Lead software engineer / scientific reviewer.

This document is an honest audit. It states what is physically justified, what
is engineering judgement, what is literature-derived, and what is **arbitrary**
and therefore must be treated as a tuning parameter rather than a fact. It does
**not** invent scientific claims or references.

---

## 1. Purpose and validity envelope

`cssd` is a **transparent, deterministic screening tool**, not a reservoir
simulator. It ranks candidate formations on relative suitability for
geological CO₂ storage from sparse, early-stage data. Every number it emits is
traceable to a YAML threshold or weight. It deliberately does **not** model:
multiphase flow, plume migration, geomechanics, reactive transport, or
time-dependent pressure build-up. Outputs are screening scores (0–100) and
qualitative recommendations, suitable for high-grading a portfolio — never for
storage-permit decisions. This envelope is the single most important context
for everything below.

---

## 2. Assumption classification

Each assumption is tagged: **[P]** physically justified, **[L]** literature-
derived, **[E]** engineering judgement, **[A]** arbitrary (defensible default
but not derivable from theory or a cited source). Arbitrary items are the ones
a reviewer should challenge first; they are all isolated in YAML and are tuning
parameters, not facts.

### 2.1 Thermodynamic / depth

| Assumption | Value | Tag | Notes |
|---|---|---|---|
| CO₂ critical point | 31.1 °C / 7.38 MPa | **[P]** | Physical constant (NIST). Used only as commentary; not in arithmetic. |
| Minimum storage depth | 800 m | **[L]** | IPCC SRCCS Ch.5 — widely accepted supercritical-depth screen. |
| Min injection temperature | 35 °C | **[E]** | Dense-phase margin above Tc. Reasonable but not a hard physical line. |
| High-temperature penalty onset | 130 °C | **[E]/[A]** | Material/well-integrity concern. The exact onset is judgement; the penalty *magnitude* (→50) is **[A]**. |
| Overpressure penalty onset | 4000 m | **[E]** | Proxy for drilling/overpressure risk; basin-specific in reality. |

### 2.2 Fracture-pressure gradient (injectivity)

| Assumption | Value | Tag |
|---|---|---|
| Fracture gradient | 0.0181 MPa/m (≈15 ppg EMW) | **[E]** |

A **single constant** fracture gradient is used to derive the injection
pressure margin. 0.0181 MPa/m ≈ 0.80 psi/ft, i.e. ~80 % of a 1 psi/ft
lithostatic gradient. **Reviewer caveat:** this is *not* unambiguously
"conservative." A higher assumed fracture gradient produces a *larger* pressure
margin and therefore a *more favourable* injectivity score. The conservative
direction for screening would be a *lower* gradient. The current value is a
plausible mid-basin estimate and is correctly flagged in `assumptions.md` as
requiring LOT/XLOT/minifrac calibration; the "conservative" wording there
should be read as "typical, pending site data," not "lower-bound." Now sourced
from `thresholds.yaml`-adjacent documentation; still hard-coded in
`injectivity_engine` (see §4, Weakness W2).

### 2.3 Capacity, injectivity, containment thresholds

The piecewise breakpoints for porosity, net thickness, permeability,
pressure margin, caprock thickness, fault proximity and legacy well density are
**[L]/[E]**: the *ranges* track published guidance (NETL BP-Storage, IPCC
SRCCS, SPE 139428, IEAGHG 2011/06, DNV-RP guidance), but the *exact* anchor
values and the **score anchors** (0/20/50/75–80/100) are **[E]/[A]** — a smooth
desirability mapping chosen for interpretability, not measured.

The categorical maps — `reservoir_type_scores`, `structural_setting_multipliers`,
`caprock_quality.category_scores` — are **[E]** expert-elicitation-style
rankings. Their ordinal order is defensible (saline aquifer > depleted gas >
… > shale); the specific numeric gaps are **[A]**.

### 2.4 Weights

Component weights (capacity 0.30 / injectivity 0.30 / containment 0.40) and all
sub-weights are **[E]**. The qualitative claim "containment is the gating
factor" is well supported by CCS guidance; the exact 0.40 is judgement. The
`data_confidence_sub_weights` are **[A]** (hand-assigned per-parameter
importances that happen to sum to 1.0). These are the most consequential
arbitrary inputs and are the prime target for the new sensitivity tooling.

### 2.5 Hard stops

| Hard stop | Threshold | Tag |
|---|---|---|
| Depth < 800 m | supercritical screen | **[L]** |
| Porosity < 0.03 | negligible capacity | **[E]** |
| Permeability < 0.5 mD | impractical injectivity | **[E]/[L]** |
| Fault within 200 m | structural integrity unconfirmed | **[A]** |
| Poor caprock AND thickness < 10 m | seal failure risk | **[E]** |

The 200 m fault buffer is **arbitrary** (a screening-convenient round number;
NETL discusses a ~1 km buffer for *good*, not a 200 m *hard stop*). It is
defensible as conservative but should be exposed as config, not literature.

### 2.6 Data-confidence penalty

Multiplicative penalty factor (0.40–1.00) as a function of fraction of
parameters present is **[E]**. The 0.40 floor is **[A]** (prevents score
inflation from near-empty inputs). The penalty treats all 13 parameters as
equally informative — explicitly acknowledged as a simplification in
`assumptions.md`.

---

## 3. Methodology findings

### 3.1 Piecewise scoring continuity (confirmed characteristic, not a bug)

`piecewise_score` is **monotonic non-decreasing** but **not continuous**: at
`good_max` it steps from the `good` anchor (e.g. 80) to the `excellent` cap
(100). Example (permeability): 100 mD → 80, 100.001 mD → 100. The `excellent_min`
breakpoint present in every block is **dead config** — never read by the
scorer. This is now documented in `thresholds.yaml` and pinned by a regression
test. It does not affect monotonicity or ranking stability, but it does mean a
formation just below an anchor can look materially worse than one just above.
**Recommendation (future, breaking):** offer an opt-in continuous variant that
ramps `good → excellent` across `good_max .. excellent_min`; left out here to
preserve backward-compatible outputs and the existing regression suite.

### 3.2 No uncertainty propagation → **addressed**

Previously the tool emitted a single point score with no quantification of how
input uncertainty maps to category risk; the `tornado.py` visualisation applied
an undocumented ±30 % raw-value perturbation mislabelled as a "±20-point
sub-score" swing. This review adds a first-class, deterministic
`uncertainty` module (`monte_carlo_assessment`, `sensitivity_oat`) that
propagates per-parameter uncertainty through the *unchanged* pipeline and
reports the adjusted-score distribution and per-category probabilities. See
`docs/uncertainty.md`. The point score is unchanged; uncertainty is additive.

### 3.3 Interpolation

Linear interpolation (`_lerp`) between anchors is appropriate for a desirability
score and is numerically stable (guards the `x1 == x0` degenerate case). No
issue.

### 3.4 Determinism / reproducibility

The pipeline is pure given inputs + config (frozen models, cached YAML). The
new Monte Carlo path is seeded via `numpy.random.default_rng(seed)` with the
full sample matrix drawn up front in a fixed parameter order, so results are
reproducible bit-for-bit and independent of dict insertion order (tested).

---

## 4. Engineering review & weaknesses

| ID | Severity | Finding | Status |
|---|---|---|---|
| **W1** | Low | Stale `thresholds.yaml` header comment misdescribed the ramp (omitted `unsuitable_max`/`excellent`). | **Fixed** (prior review) |
| **W2** | Medium | "No hard-coded numbers" design principle was violated in Python: fracture gradient `0.0181`, neutral score `25.0`, hard-stop thresholds (`800`, `0.03`, `0.5`, `0.2`, `10.0`), informational depth score `50.0`. | **Fixed** — moved to `constants.yaml`, read through the loader by every engine. Scores and trace strings are **byte-identical** (verified); values pinned by `tests/test_constants.py`. The hydrostatic gradient/window deliberately remains a shared code constant because it is an input-validation contract, not a scoring parameter (see §2.6 and `assumptions.md`). |
| **W3** | Low | `_TOTAL_SCORED_PARAMS = 13` must match `weights.yaml`; a mismatch would silently skew confidence. | **Fixed** — `ConfigLoader.validate()` asserts the count and that every weight group sums to 1.0; covered by `tests/test_config_loader.py::TestConfigValidation`. |
| **W4** | Low | `excellent_min` / `overpressure_penalty_min` keys exist in YAML but are unused by the scorer — dead/illusory config. | **Mitigated** — `validate()` now enforces `excellent_min == good_max`, converting `excellent_min` from dead config into a checked documentation invariant. The penalty-onset keys remain documentation-only by design (see §2.1). |
| **W5** | Low | `tornado.py` sensitivity logic was ad-hoc and mislabelled (a "±20-point" title over a hard-coded ±30 % raw perturbation). | **Fixed** — `tornado_chart` now delegates to `sensitivity_oat`, giving a single tested definition of sensitivity; pinned by `tests/test_visualizations.py`. The cosmetic-only `swing` kwarg (never used in computation) was replaced by an honest `perturbation` fraction. |
| **W6** | Info | Local mypy (newer than CI pin) reported pre-existing `unused-ignore`/overload issues in several engines. | **Fixed** — the whole tree is clean under `mypy --strict`; a CI mypy-version bump is still recommended. |

The `uncertainty` module and the new `constants.yaml` wiring are clean under
`ruff` and add **zero** errors under `mypy --strict`.

---

## 5. References — adequacy and gaps

`docs/references.md` already cites the right *primary* sources (ISO 27914,
IPCC SRCCS, NETL BP-Storage, SPE 139428/134891, IEAGHG 2011/06, 2010/04). The
following are honest gaps where a specific citation *should* support code but
currently does not, distinguished by type. **No references are fabricated** —
these are recommendations to locate, not claims that they say a specific number.

* **Recommended standard** — fracture-gradient / least-principal-stress
  estimation for the injectivity margin: a stress-characterisation reference
  (e.g. Zoback, *Reservoir Geomechanics*) would properly ground §2.2 and is
  currently uncited.
* **Academic literature** — permeability log-normality (the basis for the new
  lognormal sampling option) is standard but uncited; a petrophysics reference
  (e.g. Jensen et al., *Statistics for Petroleum Engineers and Geoscientists*)
  should support it.
* **Academic literature** — Monte Carlo uncertainty propagation and OAT/tornado
  sensitivity are textbook methods; a methods reference (e.g. Saltelli et al.,
  *Global Sensitivity Analysis*) should be cited for `docs/uncertainty.md`, with
  the explicit caveat that OAT is *local* and does not capture interactions.
* **Insufficient evidence** — the categorical reservoir-type and
  structural-setting scores have no single citable source; they are expert
  judgement and are labelled as such. Do not attach a spurious reference.

---

## 6. Prioritised improvement roadmap

1. **(Done)** Deterministic uncertainty + sensitivity module, tests, docs.
2. **(Done)** Correct the stale scoring-ramp documentation; document the
   piecewise discontinuity; pin it with a regression test.
3. **(Done)** Externalise the hard-coded Python constants (W2) into
   `constants.yaml` read by the loader. Scores and traces verified
   byte-identical; values pinned by `tests/test_constants.py`.
4. **(Done)** Config self-consistency check `ConfigLoader.validate()` (W3) and
   `excellent_min == good_max` invariant (W4), covered by
   `tests/test_config_loader.py::TestConfigValidation`.
5. **(Done)** `tornado.py` now consumes `sensitivity_oat` (W5),
   pinned by `tests/test_visualizations.py`.
6. **(Low, breaking — opt-in, still open)** Continuous piecewise variant (§3.1):
   ramp `good → excellent` across `good_max .. excellent_min`. Deferred to keep
   backward-compatible outputs and the existing regression suite.
7. **(Portfolio, still open)** Add the recommended references (§5) and a
   validation note against a published basin screening dataset, clearly
   labelled as indicative. This is the single highest-value remaining item for
   external credibility (see §7).

---

## 7. Portfolio assessment

Strengths relevant to European PhD admissions / CCS & geoenergy employers:
clean src-layout package, frozen-model immutability, full YAML-driven
transparency with per-number calculation traces, strong existing test coverage,
and now explicit, reproducible uncertainty quantification — a capability
reviewers specifically look for in subsurface decision tools. The honest
limitations framing (this document, `limitations.md`) is itself a credibility
signal. The principal remaining gap is empirical validation against a published
dataset; until then the tool should be presented as a *methodology
demonstrator*, which it credibly is.
