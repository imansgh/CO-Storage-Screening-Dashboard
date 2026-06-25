# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `src/cssd/config/constants.yaml`: single home for the engine constants that
  were previously hard-coded in Python (missing-parameter neutral score,
  injectivity fracture-pressure gradient, informational depth score, and the
  five hard-stop thresholds). Every scoring engine now reads them via the
  config loader. Resolves scientific-review weakness **W2**.
- `ConfigLoader.constants` property and `ConfigLoader.validate()` structural
  self-consistency check (weight groups sum to 1.0, data-confidence parameter
  count, `excellent_min == good_max`). New `ConfigValidationError`. Resolves
  weaknesses **W3** and **W4**.
- Tests: `tests/test_constants.py` (value-pinning + wiring), config-validation
  tests in `tests/test_config_loader.py`, and `tests/test_visualizations.py`
  (tornado ↔ `sensitivity_oat` contract). +19 tests (176 → 195).

### Changed
- `tornado_chart` now delegates to `cssd.uncertainty.engine.sensitivity_oat`
  for a single, tested definition of sensitivity, and reports an honest
  ±percentage one-at-a-time perturbation. The cosmetic-only `swing` keyword
  (never used in the computation) is replaced by a `perturbation` fraction.
  Resolves weakness **W5**.

### Notes
- Externalising the constants is numerically transparent: scores **and**
  calculation-trace strings are byte-identical to v0.1.0 (verified). The
  hydrostatic-consistency window stays a shared code constant by design (it is
  an input-validation contract, not a scoring parameter).

## [0.1.0] – 2026-06-23

### Added
- Initial release of CO₂ Storage Screening Dashboard.
- Four-component scoring framework: storage capacity, injectivity, containment security, data confidence.
- Externalized configuration via `weights.yaml`, `thresholds.yaml`, and `recommendation_policy.yaml`.
- Pydantic v2 frozen data models with strict validation.
- Capacity engine based on net pore volume proxies.
- Injectivity engine incorporating permeability, pressure, and temperature corrections.
- Containment engine evaluating caprock quality, fault proximity, and legacy well density.
- Risk engine aggregating component scores into a composite suitability score.
- Recommendation engine producing decision strings with explanations and required actions.
- Seven Plotly visualizations: gauge, radar, waterfall, ranking bar, spider, suitability matrix, tornado.
- Streamlit dashboard with single-formation and portfolio-comparison modes.
- FastAPI REST endpoints: `/health`, `/config`, `/assess`, `/assess/batch`, `/report/json`, `/report/excel`, `/report/pdf`.
- Report generators: JSON, Excel (openpyxl), PDF (reportlab).
- Full pytest suite covering monotonicity, determinism, validation, immutability, and API behaviour.
- GitHub Actions CI pipeline for Python 3.12 and 3.13.
- Documentation: architecture, methodology, assumptions, limitations, references.
