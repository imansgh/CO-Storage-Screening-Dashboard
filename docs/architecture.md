# Architecture

## Overview

The CO₂ Storage Screening Dashboard is structured as a layered Python application with strict separation between data models, business logic, APIs, and presentation.

```
┌──────────────────────────────────────────────────────────────────┐
│                      Presentation Layer                          │
│          Streamlit Dashboard        FastAPI REST API             │
│          dashboard/app.py           src/cssd/api/app.py          │
└──────────────────────────────┬───────────────────────────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│                       Service Layer                              │
│   Pipeline (single)         Batch (portfolio)                    │
│   services/pipeline.py      services/batch.py                    │
└──────┬──────────────┬────────────────┬──────────────┬────────────┘
       │              │                │              │
┌──────▼──────┐ ┌─────▼──────┐ ┌──────▼────┐ ┌──────▼────────────┐
│  Capacity   │ │ Injectivity│ │Containment│ │  Risk / Recom-    │
│  Engine     │ │  Engine    │ │  Engine   │ │  mendation Engine │
└──────┬──────┘ └─────┬──────┘ └──────┬────┘ └──────┬────────────┘
       └──────────────┴────────────────┴─────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│                       Configuration Layer                        │
│  weights.yaml    thresholds.yaml    recommendation_policy.yaml   │
│                  config/loader.py                                │
└──────────────────────────────────────────────────────────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────┐
│                         Model Layer                              │
│  FormationData   CapacityScore   InjectivityScore                │
│  ContainmentScore   DataConfidenceScore   StorageAssessment      │
└──────────────────────────────────────────────────────────────────┘
```

---

## Package Structure

```
src/cssd/
├── __init__.py
├── models/
│   ├── enums.py          # StrEnum types
│   ├── formation.py      # FormationData (input contract)
│   ├── scores.py         # Component score models
│   └── assessment.py     # StorageAssessment (terminal output)
├── config/
│   ├── loader.py         # ConfigLoader, piecewise_score, load_config
│   ├── weights.yaml
│   ├── thresholds.yaml
│   └── recommendation_policy.yaml
├── capacity_engine/
│   └── engine.py         # score_capacity()
├── injectivity_engine/
│   └── engine.py         # score_injectivity()
├── containment_engine/
│   └── engine.py         # score_containment()
├── risk_engine/
│   └── engine.py         # score_risk(), score_data_confidence()
├── recommendation_engine/
│   └── engine.py         # categorise(), recommend()
├── services/
│   ├── pipeline.py       # run_assessment()
│   └── batch.py          # run_batch_assessment()
├── visualizations/
│   ├── gauge.py          # gauge_chart()
│   ├── radar.py          # radar_chart()
│   ├── waterfall.py      # waterfall_chart()
│   ├── ranking.py        # ranking_bar_chart()
│   ├── spider.py         # spider_chart()
│   ├── suitability_matrix.py  # suitability_matrix_chart()
│   └── tornado.py        # tornado_chart()
├── reports/
│   ├── json_report.py    # build_json()
│   ├── excel_report.py   # build_excel()
│   └── pdf_report.py     # build_pdf()
└── api/
    ├── app.py            # FastAPI application factory
    └── schemas.py        # API request/response schemas
```

---

## Data Flow

```
FormationData (input)
       │
       ├─► score_capacity()        → CapacityScore
       ├─► score_injectivity()     → InjectivityScore
       ├─► score_containment()     → ContainmentScore (+ hard stop check)
       │
       ├─► score_data_confidence() → DataConfidenceScore
       │
       ├─► score_risk()            → (raw_score, adjusted_score, hard_stops, trace)
       │
       ├─► categorise()            → SuitabilityCategory
       │
       ├─► recommend()             → (decision, explanation, actions, cautions, limiting)
       │
       └─► StorageAssessment (output, immutable)
```

---

## Design Principles

### Immutability

All data models use `ConfigDict(frozen=True, extra="forbid")`. Once constructed, no object in the pipeline can be mutated. This ensures:
- Reproducibility: the same inputs always produce the same outputs.
- Thread safety: assessments can be run concurrently without shared mutable state.
- Auditability: no silent in-place modification of assessment results.

### Externalized Configuration

No thresholds, weights, or policy rules are hard-coded in the source modules. All numeric values and decision text live in three YAML files:
- `weights.yaml` — component and sub-component weights
- `thresholds.yaml` — scoring breakpoints and category boundaries
- `recommendation_policy.yaml` — recommendation rules, hard stops, confidence penalty

### Explainability

Every scoring function appends human-readable trace lines to a `trace: list[str]` field. The terminal `StorageAssessment.calculation_trace` contains the complete audit log from all engines, suitable for inclusion in engineering reports and regulatory submissions.

### Conservative Assumptions

All default threshold values are chosen to be conservative relative to the published literature. A formation near a boundary will be scored into the less favourable category. This is intentional to prevent the screening tool from generating false confidence.

---

## Configuration Loading

The `ConfigLoader` uses lazy loading with instance-level caching:
- Config files are read only once per `ConfigLoader` instance.
- The module-level `load_config()` function adds an `@lru_cache(maxsize=1)` layer for process-level caching.
- A `ConfigLoader.reload()` method clears the cache for testing or hot-reload scenarios.

---

## API Design

The FastAPI application is created via a factory function `create_app()`. This pattern enables:
- Clean separation between application construction and execution.
- Simple test client creation without server startup.
- Future support for multiple application configurations (e.g., different config directories).

All API schemas are defined in `api/schemas.py` and mirror the internal Pydantic models with explicit field examples for OpenAPI documentation.
