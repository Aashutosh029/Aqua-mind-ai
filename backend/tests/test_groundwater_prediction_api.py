"""
Tests for Groundwater Stress Prediction API (Phase 12.4 Public API Simplification).
Validates simplified requests, legacy requests, telemetry auto-retrieval,
quality status handling, thread safety, determinism, and backward compatibility.
"""

import time
import pytest
import threading
from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.ml.exceptions import HistoricalContextUnavailableError
from app.ml.groundwater_stress_loader import get_loader as get_gw_stress_loader
from app.ml.prediction_service import get_prediction_service as get_gw_prediction_service
from app.ml.historical_telemetry_service import (
    TelemetryResult,
    TelemetryFeatures,
    HistoryQualityReport,
    FallbackMetadata,
    HistorySummary,
)

# Force load the production model loader for testing
loader = get_gw_stress_loader()
if not loader.is_ready:
    loader.load()

client = TestClient(app)


def make_mock_telemetry_result(
    quality_grade: str = "FULL",
    fallback_used: bool = False,
    lag_val: float = 25.5,
    rolling_val: float = 25.5,
    rolling_std: float = 0.5,
    duration_ms: float = 5.0
) -> TelemetryResult:
    """Helper to generate structured TelemetryResult mocks."""
    return TelemetryResult(
        features=TelemetryFeatures(
            lag_6h=lag_val,
            lag_24h=lag_val,
            lag_7d=lag_val,
            lag_30d=lag_val,
            rolling_7d_mean=rolling_val,
            rolling_30d_mean=rolling_val,
            rolling_30d_std=rolling_std,
        ),
        quality=HistoryQualityReport(
            quality_grade=quality_grade,
            observations_found=100 if quality_grade in ("FULL", "SUFFICIENT") else (15 if quality_grade == "DEGRADED" else 1),
            coverage_pct=85.0,
            duplicate_count=0,
            sentinel_count=0,
            missing_lags=[],
        ),
        fallback=FallbackMetadata(
            fallback_used=fallback_used,
            requested_start_date="2020-01-01",
            requested_end_date="2020-02-15",
            actual_start_date="2020-01-01" if not fallback_used else "2018-01-01",
            actual_end_date="2020-02-15" if not fallback_used else "2018-02-15",
            observation_count=100,
        ),
        summary=HistorySummary(
            district_id=15,
            observation_count=100,
            min_depth=lag_val,
            max_depth=lag_val,
            mean_depth=lag_val,
        ),
        execution_duration_ms=duration_ms,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Task 6 Phase 12.4 Integration & Public API Test Cases
# ─────────────────────────────────────────────────────────────────────────────

def test_simplified_api_request_success():
    """
    Test simplified request via public FastAPI endpoint (Phase 12.4).
    Clients provide ONLY physical coordinates, district, datetime, and current_depth.
    No telemetry fields are sent. Endpoint automatically retrieves telemetry from DB.
    """
    simplified_payload = {
        "latitude": 27.20,
        "longitude": 73.74,
        "rl_msl": 350.0,
        "district": "Jaipur",
        "datetime": "15-07-2024 12:00",
        "current_depth": 25.5,
        "allow_fallback_estimates": False,
    }

    with patch("app.database.session.AsyncSessionLocal") as mock_session_maker, \
         patch("app.ml.prediction_service.GroundwaterPredictionService._resolve_district_id", return_value=15), \
         patch("app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features") as mock_get_telemetry:
        
        mock_session = AsyncMock()
        mock_session_maker.return_value = mock_session
        mock_get_telemetry.return_value = make_mock_telemetry_result(quality_grade="FULL")

        response = client.post("/api/v1/groundwater/predict", json=simplified_payload)

    assert response.status_code == 200
    data = response.json()
    assert "prediction" in data
    assert data["prediction"] in ("Safe", "Semi-Critical", "Critical", "Over-Exploited")
    assert data["telemetry_source"] == "database"
    assert data["telemetry_quality"] == "FULL"
    assert data["fallback_used"] is False
    assert "explanation" in data and data["explanation"] is not None
    assert "action_plan" in data and data["action_plan"] is not None


def test_legacy_api_request_success():
    """
    Test legacy request via public FastAPI endpoint (Phase 12.4 Backward Compatibility).
    Legacy clients send full historical telemetry fields. Endpoint preserves client fields
    and skips database retrieval.
    """
    legacy_payload = {
        "latitude": 27.20,
        "longitude": 73.74,
        "rl_msl": 350.0,
        "district": "Nagaur",
        "datetime": "15-07-2024 12:00",
        "current_depth": 25.5,
        "lag_6h": 25.4,
        "lag_24h": 25.3,
        "lag_7d": 24.8,
        "lag_30d": 23.0,
        "rolling_7d_mean": 25.1,
        "rolling_30d_mean": 24.5,
        "rolling_30d_std": 0.8,
        "allow_fallback_estimates": False,
    }

    with patch(
        "app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features",
        side_effect=AssertionError("HistoricalTelemetryService should NOT be called for legacy manual requests!"),
    ):
        response = client.post("/api/v1/groundwater/predict", json=legacy_payload)

    assert response.status_code == 200
    data = response.json()
    assert "prediction" in data
    assert data["telemetry_source"] == "client"
    assert data["telemetry_quality"] == "FULL"
    assert data["fallback_used"] is False


@patch("app.database.session.AsyncSessionLocal")
@patch("app.ml.prediction_service.GroundwaterPredictionService._resolve_district_id")
@patch("app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features")
def test_telemetry_source_consistency_check(
    mock_get_historical_features,
    mock_resolve_district,
    mock_session_maker
):
    """
    Consistency Check (Phase 12.4 requirement):
    Verify telemetry_source is set consistently across all 3 scenarios:
    1. Client supplies telemetry -> 'client'
    2. Retrieved from DB        -> 'database'
    3. Fallback estimation      -> 'fallback'
    """
    mock_session = AsyncMock()
    mock_session_maker.return_value = mock_session
    mock_resolve_district.return_value = 15

    svc = get_gw_prediction_service()

    # Scenario 1: Client supplies telemetry
    payload_client = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Nagaur",
        "current_depth": 25.5, "lag_6h": 25.4, "lag_24h": 25.3, "lag_7d": 24.8,
        "lag_30d": 23.0, "rolling_7d_mean": 25.1, "rolling_30d_mean": 24.5, "rolling_30d_std": 0.8,
    }
    res_client = svc.predict(payload_client)
    assert res_client["telemetry_source"] == "client"

    # Scenario 2: Retrieved from DB
    payload_db = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Jaipur", "current_depth": 25.5
    }
    mock_get_historical_features.return_value = make_mock_telemetry_result(quality_grade="FULL", fallback_used=False)
    res_db = svc.predict(payload_db)
    assert res_db["telemetry_source"] == "database"

    # Scenario 3: Fallback estimation
    mock_get_historical_features.return_value = make_mock_telemetry_result(quality_grade="INSUFFICIENT", fallback_used=True)
    res_fallback = svc.predict(payload_db, allow_fallback_estimates=True)
    assert res_fallback["telemetry_source"] == "fallback"


def test_manual_telemetry_request_success():
    """
    Test manual telemetry request service directly.
    """
    payload = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Nagaur",
        "datetime": "15-07-2024 12:00", "current_depth": 25.5,
        "lag_6h": 25.4, "lag_24h": 25.3, "lag_7d": 24.8, "lag_30d": 23.0,
        "rolling_7d_mean": 25.1, "rolling_30d_mean": 24.5, "rolling_30d_std": 0.8,
    }
    svc = get_gw_prediction_service()
    with patch(
        "app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features",
        side_effect=AssertionError("HistoricalTelemetryService should NOT be called for manual requests!"),
    ):
        result = svc.predict(payload, allow_fallback_estimates=False)

    assert result["prediction"] in ("Safe", "Semi-Critical", "Critical", "Over-Exploited")
    assert result["telemetry_source"] == "client"


@patch("app.database.session.AsyncSessionLocal")
@patch("app.ml.prediction_service.GroundwaterPredictionService._resolve_district_id")
@patch("app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features")
def test_automatic_telemetry_request_success(
    mock_get_historical_features,
    mock_resolve_district,
    mock_session_maker
):
    """
    Test automatic telemetry retrieval service directly.
    """
    payload = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Jaipur",
        "datetime": "15-07-2024 12:00", "current_depth": 25.5,
    }
    mock_session = AsyncMock()
    mock_session_maker.return_value = mock_session
    mock_resolve_district.return_value = 15
    mock_get_historical_features.return_value = make_mock_telemetry_result(quality_grade="SUFFICIENT")

    svc = get_gw_prediction_service()
    result = svc.predict(payload, allow_fallback_estimates=False)

    assert result["prediction"] in ("Safe", "Semi-Critical", "Critical", "Over-Exploited")
    assert result["telemetry_source"] == "database"


@patch("app.database.session.AsyncSessionLocal")
@patch("app.ml.prediction_service.GroundwaterPredictionService._resolve_district_id")
@patch("app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features")
def test_telemetry_quality_degraded(
    mock_get_historical_features,
    mock_resolve_district,
    mock_session_maker
):
    payload = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Jaipur",
        "datetime": "15-07-2024 12:00", "current_depth": 25.5,
    }
    mock_session = AsyncMock()
    mock_session_maker.return_value = mock_session
    mock_resolve_district.return_value = 15
    mock_get_historical_features.return_value = make_mock_telemetry_result(quality_grade="DEGRADED")

    svc = get_gw_prediction_service()
    result = svc.predict(payload, allow_fallback_estimates=False)

    assert result["telemetry_quality"] == "DEGRADED"


@patch("app.database.session.AsyncSessionLocal")
@patch("app.ml.prediction_service.GroundwaterPredictionService._resolve_district_id")
@patch("app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features")
def test_telemetry_quality_insufficient_strict(
    mock_get_historical_features,
    mock_resolve_district,
    mock_session_maker
):
    payload = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Jaipur",
        "datetime": "15-07-2024 12:00", "current_depth": 25.5, "allow_fallback_estimates": False,
    }
    mock_session = AsyncMock()
    mock_session_maker.return_value = mock_session
    mock_resolve_district.return_value = 15
    mock_get_historical_features.side_effect = HistoricalContextUnavailableError(["lag_6h", "lag_24h"])

    svc = get_gw_prediction_service()
    with pytest.raises(HistoricalContextUnavailableError):
        svc.predict(payload, allow_fallback_estimates=False)


@patch("app.database.session.AsyncSessionLocal")
@patch("app.ml.prediction_service.GroundwaterPredictionService._resolve_district_id")
@patch("app.ml.historical_telemetry_service.HistoricalTelemetryService.get_historical_features")
def test_telemetry_quality_insufficient_fallback(
    mock_get_historical_features,
    mock_resolve_district,
    mock_session_maker
):
    payload = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Jaipur",
        "datetime": "15-07-2024 12:00", "current_depth": 25.5, "allow_fallback_estimates": True,
    }
    mock_session = AsyncMock()
    mock_session_maker.return_value = mock_session
    mock_resolve_district.return_value = 15
    mock_get_historical_features.return_value = make_mock_telemetry_result(quality_grade="INSUFFICIENT", fallback_used=True)

    svc = get_gw_prediction_service()
    result = svc.predict(payload, allow_fallback_estimates=True)

    assert result["telemetry_quality"] == "INSUFFICIENT"
    assert result["telemetry_source"] == "fallback"


def test_prediction_determinism():
    payload = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Nagaur",
        "datetime": "15-07-2024 12:00", "current_depth": 25.5,
        "lag_6h": 25.4, "lag_24h": 25.3, "lag_7d": 24.8, "lag_30d": 23.0,
        "rolling_7d_mean": 25.1, "rolling_30d_mean": 24.5, "rolling_30d_std": 0.8,
    }
    svc = get_gw_prediction_service()
    r1 = svc.predict(payload, allow_fallback_estimates=False)
    r2 = svc.predict(payload, allow_fallback_estimates=False)

    assert r1["prediction"] == r2["prediction"]
    assert r1["class_id"] == r2["class_id"]


def test_prediction_thread_safety():
    payload = {
        "latitude": 27.20, "longitude": 73.74, "rl_msl": 350.0, "district": "Nagaur",
        "datetime": "15-07-2024 12:00", "current_depth": 25.5,
        "lag_6h": 25.4, "lag_24h": 25.3, "lag_7d": 24.8, "lag_30d": 23.0,
        "rolling_7d_mean": 25.1, "rolling_30d_mean": 24.5, "rolling_30d_std": 0.8,
    }
    svc = get_gw_prediction_service()
    results = []
    errors = []

    def make_request():
        try:
            res = svc.predict(payload, allow_fallback_estimates=False)
            results.append(res)
        except Exception as e:
            errors.append(str(e))

    threads = [threading.Thread(target=make_request) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"Concurrent thread requests produced errors: {errors}"
    assert len(results) == 5


def test_crop_prediction_still_functional():
    payload = {
        "n": 90.0, "p": 42.0, "k": 43.0, "temperature": 20.88,
        "humidity": 82.0, "ph": 6.5, "rainfall": 202.94
    }
    response = client.post("/api/crop/predict", json=payload)
    assert response.status_code == 200


def test_existing_groundwater_overview_endpoint():
    response = client.get("/api/v1/groundwater/overview")
    assert response.status_code == 200
