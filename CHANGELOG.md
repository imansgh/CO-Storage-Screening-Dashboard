# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
