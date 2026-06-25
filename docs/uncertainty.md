# Uncertainty Quantification & Sensitivity

The deterministic pipeline returns a single *adjusted score* per formation.
Early-stage screening inputs are uncertain, and a point score hides whether a
formation sits safely inside a suitability category or balances on a boundary.
The `cssd.uncertainty` module quantifies this **without changing the scoring
methodology** — it repeatedly runs the existing, unmodified pipeline.

Two complementary tools are provided. Both are deterministic and reproducible.

---

## 1. Monte Carlo propagation — `monte_carlo_assessment`

### What it does
Each *present* continuous input is treated as a random variable centred on its
reported value; categorical inputs (reservoir type, structural setting, caprock
quality) and missing inputs are held fixed. `n_samples` realisations are drawn,
each is scored by the standard pipeline, and the distribution of the adjusted
score is summarised, together with the probability of landing in each
suitability category.

### Sampling model
For each parameter an uncertainty is given as a **coefficient of variation**
`cv = std / |mean|` and a distribution family:

| Family | Use for | Formula (z ~ N(0,1)) |
|---|---|---|
| `normal` | symmetric, additive error | `x = mean + cv·\|mean\|·z` |
| `lognormal` | strictly positive, right-skewed (e.g. permeability) | `x = mean · exp(σz − σ²/2)`, `σ = √ln(1+cv²)` |

The lognormal form is **mean-preserving**: the arithmetic mean of the samples
stays at the reported value for any `cv`. Permeability defaults to lognormal
because permeability is classically log-normally distributed (see
`scientific_review.md` §5 for the reference gap on this point).

### Physical admissibility
Every sample is clipped to the bounds enforced by `FormationData`, and sampled
reservoir pressure is additionally clipped to the validator's hydrostatic
window (`0.5×–2.5×` hydrostatic at the sampled depth). No physically
inadmissible formation is ever scored. Clipping (rather than rejection
sampling) is used so the result is deterministic; with the default `cv` values
clipping is rare and its effect on the summary is negligible.

### Reproducibility
Sampling uses `numpy.random.default_rng(seed)` with the full standard-normal
matrix drawn up front in a **fixed, sorted parameter order**. The result is
therefore independent of dictionary insertion order and reproducible
bit-for-bit for a given `(formation, uncertainty, n_samples, seed, config)`.
Setting every `cv = 0` reproduces the deterministic assessment exactly — this
is asserted by `tests/test_uncertainty.py`.

### Example
```python
from cssd.models.formation import FormationData
from cssd.uncertainty import monte_carlo_assessment, ParameterUncertainty, Distribution

formation = FormationData(formation_id="A1", name="Aquifer 1", depth_m=1800,
                          pressure_mpa=18, temperature_c=64, porosity=0.18,
                          permeability_md=40, net_thickness_m=45)

result = monte_carlo_assessment(
    formation,
    uncertainty={
        "porosity": ParameterUncertainty(cv=0.15),
        "permeability_md": ParameterUncertainty(distribution=Distribution.LOGNORMAL, cv=0.5),
    },
    n_samples=2000, seed=42,
)
print(result.mean, result.p10, result.p90)
print(result.category_probabilities)   # e.g. {"Good": 0.71, "Moderate": 0.29}
```
Fields absent from the `uncertainty` map fall back to `config/uncertainty.yaml`.

---

## 2. One-at-a-time sensitivity — `sensitivity_oat`

Moves each present input to `(1 ± perturbation)` times its value (clipped to
bounds), holding all others fixed, and returns the inputs sorted by the
resulting **swing** in adjusted score — the natural ordering for a tornado
diagram. It is fast, fully explainable, and deterministic.

**Important limitation:** OAT is a *local* probe. It ignores parameter
correlations and interactions and reflects only the immediate neighbourhood of
the reported value. For interaction-aware importance, use the Monte Carlo
distribution (and, in future, a variance-based global method — see roadmap).

---

## 3. Default uncertainties are placeholders

The `cv` values in `config/uncertainty.yaml` are **engineering-judgement
placeholders**, not basin-specific measurements. They make the machinery usable
out of the box but **must** be replaced with values derived from the actual
measurement programme (log/core precision, seismic depth-conversion error,
well-test repeatability) before any quantitative interpretation. This is the
same caveat that applies to the screening thresholds themselves.
