"""FastAPI application factory and route registration.

Endpoints
---------
GET  /health           – Liveness check.
GET  /config           – Export active configuration summary.
POST /assess           – Screen a single formation.
POST /assess/batch     – Screen a portfolio (up to 50 formations).
POST /report/json      – Assess and return structured JSON report.
POST /report/excel     – Assess and return Excel workbook.
POST /report/pdf       – Assess and return PDF report.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response

from cssd import __version__
from cssd.api.schemas import (
    AssessmentResponse,
    BatchRequest,
    BatchResponse,
    ConfigResponse,
    FormationRequest,
    HealthResponse,
)
from cssd.config.loader import load_config
from cssd.models.assessment import StorageAssessment
from cssd.models.formation import FormationData
from cssd.reports.excel_report import build_excel
from cssd.reports.json_report import build_json
from cssd.reports.pdf_report import build_pdf
from cssd.services.batch import run_batch_assessment
from cssd.services.pipeline import run_assessment

__all__ = ["create_app"]


def _to_formation(req: FormationRequest) -> FormationData:
    return FormationData(**req.model_dump())


def _to_response(assessment: StorageAssessment) -> AssessmentResponse:
    return AssessmentResponse(**assessment.model_dump())


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        Configured :class:`FastAPI` instance.

    """
    app = FastAPI(
        title="CO₂ Storage Screening Dashboard API",
        description=(
            "Transparent decision-support API for preliminary screening of "
            "geological CO₂ storage opportunities."
        ),
        version=__version__,
        license_info={"name": "MIT"},
    )

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    def health() -> HealthResponse:
        """Liveness check."""
        return HealthResponse(status="ok", version=__version__)

    @app.get("/config", response_model=ConfigResponse, tags=["System"])
    def get_config() -> ConfigResponse:
        """Return the active configuration summary."""
        cfg = load_config()
        cw = cfg.weights["component_weights"]
        cats = cfg.thresholds["suitability_categories"]
        hard_stops = [hs["criterion"] for hs in cfg.policy["hard_stops"]]
        return ConfigResponse(
            component_weights={k: float(v) for k, v in cw.items()},
            suitability_categories={
                k: {"label": v["label"], "min_score": float(v["min_score"])}
                for k, v in cats.items()
            },
            hard_stop_criteria=hard_stops,
        )

    @app.post("/assess", response_model=AssessmentResponse, tags=["Screening"])
    def assess(request: FormationRequest) -> AssessmentResponse:
        """Screen a single formation."""
        try:
            formation = _to_formation(request)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result = run_assessment(formation)
        return _to_response(result)

    @app.post("/assess/batch", response_model=BatchResponse, tags=["Screening"])
    def assess_batch(request: BatchRequest) -> BatchResponse:
        """Screen a portfolio of formations (ranked by adjusted score)."""
        try:
            formations = [_to_formation(r) for r in request.formations]
        except Exception as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        results = run_batch_assessment(formations)
        return BatchResponse(
            count=len(results),
            assessments=[_to_response(r) for r in results],
        )

    @app.post("/report/json", tags=["Reports"])
    def report_json(request: FormationRequest) -> Response:
        """Return a structured JSON report for a single formation."""
        formation = _to_formation(request)
        assessment = run_assessment(formation)
        payload = build_json(assessment)
        return Response(
            content=payload,
            media_type="application/json",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{assessment.formation_id}_report.json"'
                )
            },
        )

    @app.post("/report/excel", tags=["Reports"])
    def report_excel(request: BatchRequest) -> Response:
        """Return an Excel workbook for a batch of formations."""
        formations = [_to_formation(r) for r in request.formations]
        results = run_batch_assessment(formations)
        payload = build_excel(results)
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="co2_screening_report.xlsx"'},
        )

    @app.post("/report/pdf", tags=["Reports"])
    def report_pdf(request: FormationRequest) -> Response:
        """Return a PDF report for a single formation."""
        formation = _to_formation(request)
        assessment = run_assessment(formation)
        payload = build_pdf(assessment)
        return Response(
            content=payload,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{assessment.formation_id}_report.pdf"'
                )
            },
        )

    return app


app = create_app()
