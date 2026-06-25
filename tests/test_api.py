"""Tests for the FastAPI endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from cssd.api.app import create_app


@pytest.fixture(scope="module")
def client() -> TestClient:
    app = create_app()
    return TestClient(app)


_GOOD_FORMATION = {
    "formation_id": "API-TEST-001",
    "name": "API Test Formation",
    "depth_m": 1800.0,
    "pressure_mpa": 18.5,
    "temperature_c": 65.0,
    "porosity": 0.18,
    "permeability_md": 50.0,
    "net_thickness_m": 80.0,
    "salinity_g_per_l": 150.0,
    "caprock_quality": "good",
    "caprock_thickness_m": 60.0,
    "reservoir_type": "saline_aquifer",
    "structural_setting": "anticline",
    "distance_to_faults_km": 5.0,
    "legacy_well_density_per_km2": 0.05,
    "data_quality_notes": "",
}

_SHALLOW_FORMATION = {
    "formation_id": "API-SHALLOW-001",
    "name": "Shallow Test Formation",
    "depth_m": 400.0,
    "pressure_mpa": 4.0,
    "temperature_c": 18.0,
    "caprock_quality": "poor",
    "caprock_thickness_m": 5.0,
    "distance_to_faults_km": 0.1,
    "legacy_well_density_per_km2": 0.0,
    "data_quality_notes": "",
}


class TestHealthEndpoint:
    def test_health_ok(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_status_field(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.json()["status"] == "ok"

    def test_health_version_field(self, client: TestClient) -> None:
        response = client.get("/health")
        assert "version" in response.json()


class TestConfigEndpoint:
    def test_config_returns_200(self, client: TestClient) -> None:
        response = client.get("/config")
        assert response.status_code == 200

    def test_config_has_component_weights(self, client: TestClient) -> None:
        response = client.get("/config")
        data = response.json()
        assert "component_weights" in data

    def test_config_weights_sum_to_one(self, client: TestClient) -> None:
        response = client.get("/config")
        weights = response.json()["component_weights"]
        total = sum(weights.values())
        assert abs(total - 1.0) < 0.01

    def test_config_has_hard_stops(self, client: TestClient) -> None:
        response = client.get("/config")
        data = response.json()
        assert "hard_stop_criteria" in data
        assert len(data["hard_stop_criteria"]) > 0


class TestAssessEndpoint:
    def test_assess_returns_200(self, client: TestClient) -> None:
        response = client.post("/assess", json=_GOOD_FORMATION)
        assert response.status_code == 200

    def test_assess_has_adjusted_score(self, client: TestClient) -> None:
        response = client.post("/assess", json=_GOOD_FORMATION)
        data = response.json()
        assert "adjusted_score" in data
        assert 0.0 <= data["adjusted_score"] <= 100.0

    def test_assess_has_category(self, client: TestClient) -> None:
        response = client.post("/assess", json=_GOOD_FORMATION)
        data = response.json()
        assert "category" in data
        assert data["category"] in ["Excellent", "Good", "Moderate", "Marginal", "Unsuitable"]

    def test_assess_has_recommendation(self, client: TestClient) -> None:
        response = client.post("/assess", json=_GOOD_FORMATION)
        data = response.json()
        assert "recommendation" in data

    def test_assess_has_calculation_trace(self, client: TestClient) -> None:
        response = client.post("/assess", json=_GOOD_FORMATION)
        data = response.json()
        assert "calculation_trace" in data
        assert len(data["calculation_trace"]) > 5

    def test_assess_shallow_formation_hard_stop(self, client: TestClient) -> None:
        response = client.post("/assess", json=_SHALLOW_FORMATION)
        assert response.status_code == 200
        data = response.json()
        assert data["adjusted_score"] == 0.0
        assert len(data["hard_stops_triggered"]) > 0

    def test_assess_minimal_formation(self, client: TestClient) -> None:
        minimal = {"formation_id": "MIN-001", "name": "Minimal"}
        response = client.post("/assess", json=minimal)
        assert response.status_code == 200

    def test_assess_invalid_extra_field(self, client: TestClient) -> None:
        bad = {**_GOOD_FORMATION, "nonexistent_field": 999}
        response = client.post("/assess", json=bad)
        assert response.status_code == 422

    def test_assess_determinism(self, client: TestClient) -> None:
        r1 = client.post("/assess", json=_GOOD_FORMATION).json()
        r2 = client.post("/assess", json=_GOOD_FORMATION).json()
        assert r1["adjusted_score"] == r2["adjusted_score"]


class TestBatchAssessEndpoint:
    def test_batch_assess_returns_200(self, client: TestClient) -> None:
        payload = {"formations": [_GOOD_FORMATION, _SHALLOW_FORMATION]}
        response = client.post("/assess/batch", json=payload)
        assert response.status_code == 200

    def test_batch_count_matches(self, client: TestClient) -> None:
        payload = {"formations": [_GOOD_FORMATION, _SHALLOW_FORMATION]}
        response = client.post("/assess/batch", json=payload)
        data = response.json()
        assert data["count"] == 2

    def test_batch_sorted_descending(self, client: TestClient) -> None:
        payload = {"formations": [_SHALLOW_FORMATION, _GOOD_FORMATION]}
        response = client.post("/assess/batch", json=payload)
        data = response.json()
        scores = [a["adjusted_score"] for a in data["assessments"]]
        assert scores == sorted(scores, reverse=True)

    def test_batch_empty_list_422(self, client: TestClient) -> None:
        response = client.post("/assess/batch", json={"formations": []})
        assert response.status_code == 422


class TestReportEndpoints:
    def test_json_report_200(self, client: TestClient) -> None:
        response = client.post("/report/json", json=_GOOD_FORMATION)
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

    def test_excel_report_200(self, client: TestClient) -> None:
        payload = {"formations": [_GOOD_FORMATION]}
        response = client.post("/report/excel", json=payload)
        assert response.status_code == 200
        ct = response.headers["content-type"]
        assert "spreadsheetml" in ct

    def test_pdf_report_200(self, client: TestClient) -> None:
        response = client.post("/report/pdf", json=_GOOD_FORMATION)
        assert response.status_code == 200
        assert "pdf" in response.headers["content-type"]

    def test_json_report_parseable(self, client: TestClient) -> None:
        import json

        response = client.post("/report/json", json=_GOOD_FORMATION)
        data = json.loads(response.content)
        assert "adjusted_score" in data

    def test_excel_report_nonzero_bytes(self, client: TestClient) -> None:
        payload = {"formations": [_GOOD_FORMATION]}
        response = client.post("/report/excel", json=payload)
        assert len(response.content) > 1000

    def test_pdf_report_starts_with_pdf_magic(self, client: TestClient) -> None:
        response = client.post("/report/pdf", json=_GOOD_FORMATION)
        assert response.content[:4] == b"%PDF"
