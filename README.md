# CO₂ Storage Screening Dashboard

> **Transparent, engineering-oriented decision-support platform for preliminary screening of geological CO₂ storage opportunities.**

[![CI](https://github.com/imansgh/CO-Storage-Screening-Dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/imansgh/CO-Storage-Screening-Dashboard/actions)
[![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

---

## Overview

The CO₂ Storage Screening Dashboard (`cssd`) is a **preliminary screening tool** for geological CO₂ storage site evaluation. It implements a four-component, fully explainable scoring framework derived from published engineering standards (ISO 27914, IPCC SRCCS, NETL Best Practices).

This project demonstrates the transition from petroleum engineering towards **geoenergy and digital subsurface engineering**, applying conservative engineering judgement to a carbon capture and storage (CCS) decision-support context.

**This is a screening tool — not a reservoir simulator and not a regulatory certification framework.**

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│              Presentation Layer                                  │
│   Streamlit Dashboard          FastAPI REST API                  │
│   dashboard/app.py             /health /assess /report           │
└──────────────────────┬───────────────────────────────────────────┘
                       │
┌──────────────────────▼───────────────────────────────────────────┐
│              Service Layer                                        │
│   run_assessment()       run_batch_assessment()                   │
└──────┬───────────────┬──────────────┬────────────────────────────┘
       │               │              │
  Capacity        Injectivity    Containment ──► Hard Stops
  Engine          Engine         Engine
       └───────────────┴──────────────┘
                       │
              Risk Engine (aggregation + confidence penalty)
                       │
              Recommendation Engine
                       │
              StorageAssessment (immutable output)
                       │
         ┌─────────────┼──────────────┐
        JSON         Excel           PDF
```

---

## Scoring Framework

| Component | Weight | Key Inputs |
|---|---|---|
| **Storage Capacity** | 30% | Porosity, net thickness, reservoir type |
| **Injectivity** | 30% | Permeability, pressure margin, temperature |
| **Containment Security** | 40% | Caprock quality/thickness, fault proximity, legacy wells |
| **Data Confidence** | Penalty | Parameter completeness fraction |

> Scores are 0–100. All thresholds live in YAML configuration files. No hard-coded values in source code.

---

## Pipeline Workflow

```
FormationData ──► Capacity Engine
                ──► Injectivity Engine
                ──► Containment Engine (+ hard stops)
                        │
                ──► Risk Engine (composite + confidence penalty)
                        │
                ──► Recommendation Engine
                        │
              StorageAssessment
                  ├── adjusted_score (0–100)
                  ├── category (Excellent / Good / Moderate / Marginal / Unsuitable)
                  ├── recommendation (Suitable / … / Not recommended)
                  ├── dominant_limiting_factors
                  ├── required_actions
                  └── calculation_trace (full audit log)
```

---

## Suitability Categories

| Category | Score Range | Meaning |
|---|---|---|
| **Excellent** | 80–100 | Strong candidate; proceed to detailed characterisation |
| **Good** | 65–79 | Good candidate; targeted data acquisition recommended |
| **Moderate** | 45–64 | Further study required before advancing |
| **Marginal** | 25–44 | Significant deficiencies; de-prioritise |
| **Unsuitable** | 0–24 | Does not meet minimum criteria; not recommended |

---

## Recommendation Decisions

| Decision | Trigger |
|---|---|
| Suitable | Score ≥ 65, no hard stops, medium+ confidence |
| Suitable with caution | Score ≥ 50, no hard stops |
| Additional characterisation required | Moderate, score ≥ 35 |
| Further study required | Marginal |
| Not recommended | Hard stop triggered or Unsuitable |

---

## Hard-Stop Criteria

Any of the following conditions immediately classifies a formation as **Not recommended**, regardless of composite score:

- Formation top depth < **800 m** (CO₂ sub-critical)
- Porosity < **3%** (insufficient pore volume)
- Permeability < **0.5 mD** (effectively impermeable)
- Caprock quality = poor AND thickness < **10 m**
- Distance to mapped faults < **200 m**

---

## Installation

```bash
# Clone the repository
git clone https://github.com/imansgh/CO-Storage-Screening-Dashboard.git
cd CO-Storage-Screening-Dashboard

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install the package with all dependencies
pip install -e ".[all,dev]"
```

---

## Quick Start

### Python API

```python
from cssd.models.enums import CaprockQuality, ReservoirType, StructuralSetting
from cssd.models.formation import FormationData
from cssd.services.pipeline import run_assessment

formation = FormationData(
    formation_id="SALINE-001",
    name="Deep Saline Aquifer Alpha",
    depth_m=1800.0,
    pressure_mpa=18.5,
    temperature_c=65.0,
    porosity=0.18,
    permeability_md=50.0,
    net_thickness_m=80.0,
    caprock_quality=CaprockQuality.GOOD,
    caprock_thickness_m=60.0,
    reservoir_type=ReservoirType.SALINE_AQUIFER,
    structural_setting=StructuralSetting.ANTICLINE,
    distance_to_faults_km=5.0,
    legacy_well_density_per_km2=0.05,
)

result = run_assessment(formation)
print(f"Score: {result.adjusted_score:.1f} | Category: {result.category.value}")
print(f"Decision: {result.recommendation.value}")
print(f"Limiting factors: {result.dominant_limiting_factors}")
```

### Command Line (`cssd`)

The `cssd` console script screens formations from JSON without writing any Python:

```bash
# Screen a single formation and print a summary
cssd assess formation.json

# Screen a portfolio (JSON array) and print a ranked table
cssd batch portfolio.json

# Emit a report instead of a summary (json | excel | pdf)
cssd assess formation.json --format pdf -o report.pdf
cssd batch portfolio.json --format excel -o portfolio.xlsx

# Read from stdin and inspect the active configuration
cat formation.json | cssd assess -
cssd config
```

Input JSON fields map directly onto `FormationData`. Use `--config <dir>` to
point at a custom configuration directory.

### Streamlit Dashboard

```bash
streamlit run dashboard/app.py
```

Navigate to `http://localhost:8501` in your browser.

**Single Formation mode** — enter parameters via interactive form, receive instant assessment with gauge, radar, waterfall, spider, and tornado charts. Download PDF, Excel, or JSON reports.

**Portfolio Comparison mode** — upload a JSON array of formations or use the built-in example. View ranked results, suitability matrix, and batch download.

<!-- Screenshot placeholder: Single Formation Dashboard -->
> *Screenshot: Single formation assessment with gauge chart and component scores*

<!-- Screenshot placeholder: Portfolio Comparison -->
> *Screenshot: Portfolio ranking chart and suitability matrix*

### FastAPI (REST)

```bash
uvicorn cssd.api.app:app --reload
```

Swagger UI: `http://localhost:8000/docs`

```bash
# Screen a single formation
curl -X POST http://localhost:8000/assess \
  -H "Content-Type: application/json" \
  -d '{"formation_id": "SALINE-001", "name": "Test", "depth_m": 1800, "pressure_mpa": 18.5}'

# Health check
curl http://localhost:8000/health

# Export active configuration
curl http://localhost:8000/config
```

---

## Configuration

All thresholds, weights, recommendation policies, engine constants, and input-uncertainty defaults are in the YAML configuration files. **No engineering values are hard-coded in the scoring engines** — every number the tool emits is traceable to a YAML file.

| File | Purpose |
|---|---|
| `src/cssd/config/weights.yaml` | Component weights and sub-weights |
| `src/cssd/config/thresholds.yaml` | Scoring breakpoints and category boundaries |
| `src/cssd/config/recommendation_policy.yaml` | Decision rules, hard stops, confidence penalty |
| `src/cssd/config/constants.yaml` | Engine constants: neutral score, fracture-pressure gradient, hard-stop thresholds |
| `src/cssd/config/uncertainty.yaml` | Default per-parameter input uncertainty for Monte Carlo propagation |

`ConfigLoader.validate()` checks the structural invariants of a configuration
directory (weight groups summing to 1.0, the data-confidence parameter count,
and `excellent_min == good_max`) and raises `ConfigValidationError` on a
mismatch — call it after pointing the loader at a custom configuration.

To use a custom configuration directory:

```python
from pathlib import Path
from cssd.config.loader import ConfigLoader
from cssd.services.pipeline import run_assessment

cfg = ConfigLoader(config_dir=Path("/path/to/my/config"))
result = run_assessment(formation, config=cfg)
```

---

## Visualizations

| Chart | Description |
|---|---|
| **Gauge** | Adjusted suitability score with category colour coding |
| **Radar** | Three primary component scores on polar axes |
| **Waterfall** | Score contribution by component with confidence adjustment |
| **Spider** | All ten sub-scores with limiting-factor threshold ring |
| **Tornado** | First-order sensitivity of adjusted score to parameter variation |
| **Ranking Bar** | Portfolio ranked by adjusted score |
| **Suitability Matrix** | Capacity vs. containment scatter, bubble = injectivity |

---

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Liveness check |
| `/config` | GET | Active configuration summary |
| `/assess` | POST | Screen a single formation |
| `/assess/batch` | POST | Screen a portfolio (≤ 50 formations) |
| `/report/json` | POST | JSON report download |
| `/report/excel` | POST | Excel workbook download |
| `/report/pdf` | POST | PDF report download |

---

## Testing

```bash
# Run full test suite
pytest

# With coverage report
pytest --cov=src/cssd --cov-report=term-missing

# Specific test module
pytest tests/test_pipeline.py -v
```

Test categories:
- **Validation tests** — Pydantic model constraints and field ranges
- **Monotonicity tests** — Better inputs must produce equal or higher scores
- **Determinism tests** — Same inputs always produce identical outputs
- **Immutability tests** — Score objects cannot be mutated after construction
- **Hard-stop tests** — All hard-stop criteria correctly override composite scores
- **API tests** — All FastAPI endpoints return correct status codes and content

---

## Quality Gates

```bash
# Lint
ruff check src/ tests/

# Format check
ruff format --check src/ tests/

# Type check (strict)
mypy --strict src/cssd

# All gates
ruff check src/ tests/ && ruff format --check src/ tests/ && mypy --strict src/cssd && pytest
```

---

## Methodology

The scoring framework is documented in detail in [docs/methodology.md](docs/methodology.md).

**Key references:**
- ISO 27914:2017 — Geological storage of CO₂
- IPCC Special Report on Carbon Dioxide Capture and Storage (2005), Chapter 5
- NETL Best Practices: Site Screening, Site Selection, and Site Characterization (2017)
- SPE CCS technical reports

Full reference list: [docs/references.md](docs/references.md)

---

## Limitations

This tool is for **preliminary screening only**. It cannot perform reservoir simulation, volumetric estimation, regulatory compliance assessment, or spatial analysis. See [docs/limitations.md](docs/limitations.md) for the complete list of known limitations.

---

## Documentation

| Document | Description |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Package structure, data flow, design principles |
| [docs/methodology.md](docs/methodology.md) | Scoring framework and engineering basis |
| [docs/assumptions.md](docs/assumptions.md) | Every numeric assumption, documented |
| [docs/limitations.md](docs/limitations.md) | What this tool cannot do |
| [docs/references.md](docs/references.md) | Published sources |

---

## Citation

If you use this software in research or commercial work, please cite it using the metadata in [CITATION.cff](CITATION.cff).

---

## License

MIT — see [LICENSE](LICENSE).

---

## Disclaimer

> The CO₂ Storage Screening Dashboard produces preliminary screening scores based on conservative engineering assumptions and published guidelines. Results do not constitute a reservoir simulation, a regulatory approval, or a bankable resource estimate. All assumptions and thresholds are documented in the configuration files supplied with the software. Users are responsible for applying engineering judgment and consulting qualified professionals before making investment or operational decisions.
