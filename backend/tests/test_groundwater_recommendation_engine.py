"""
Unit and Integration Tests for AI Recommendation Engine Foundation (Phase 13.1).

Verifies recommendation generation across all 4 groundwater stress classes,
risk level mapping, response schema validation, determinism, API integration,
and backward compatibility.
"""

import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.groundwater_recommendation import GroundwaterRecommendationSchema
from app.schemas.groundwater_prediction import GroundwaterPredictionResponse
from app.services.recommendation_service import recommendation_service, RecommendationService

client = TestClient(app)

STRESS_CLASSES = ["Safe", "Semi-Critical", "Critical", "Over-Exploited"]
EXPECTED_RISK_LEVELS = {
    "Safe": "LOW",
    "Semi-Critical": "MODERATE",
    "Critical": "HIGH",
    "Over-Exploited": "VERY_HIGH",
}


@pytest.mark.parametrize("stress_class", STRESS_CLASSES)
def test_recommendation_generation_all_classes(stress_class: str):
    """
    Test RecommendationService produces valid GroundwaterRecommendationSchema
    for each of the 4 stress classes with correct risk levels and 6 required categories.
    """
    rec = recommendation_service.generate_groundwater_recommendation(stress_class)

    assert isinstance(rec, GroundwaterRecommendationSchema)
    assert rec.risk_level == EXPECTED_RISK_LEVELS[stress_class]
    assert len(rec.groundwater) >= 2
    assert len(rec.irrigation) >= 2
    assert len(rec.crop) >= 2
    assert len(rec.conservation) >= 2
    assert isinstance(rec.summary, str) and len(rec.summary) > 20


def test_stress_risk_mapping_centralized():
    """
    Test that STRESS_RISK_MAP is properly centralized in RecommendationService
    and maps all 4 stress classes accurately.
    """
    mapping = RecommendationService.STRESS_RISK_MAP
    assert mapping["Safe"] == "LOW"
    assert mapping["Semi-Critical"] == "MODERATE"
    assert mapping["Critical"] == "HIGH"
    assert mapping["Over-Exploited"] == "VERY_HIGH"


def test_recommendation_determinism():
    """
    Test that recommendation generation is 100% deterministic across multiple invocations.
    """
    for stress_class in STRESS_CLASSES:
        r1 = recommendation_service.generate_groundwater_recommendation(stress_class)
        r2 = recommendation_service.generate_groundwater_recommendation(stress_class)

        assert r1.model_dump() == r2.model_dump()


def test_case_insensitive_and_whitespace_resilience():
    """
    Test that RecommendationService handles lowercase, uppercase, and untrimmed inputs gracefully.
    """
    r_lower = recommendation_service.generate_groundwater_recommendation("over-exploited ")
    r_upper = recommendation_service.generate_groundwater_recommendation(" OVER-EXPLOITED")

    assert r_lower.risk_level == "VERY_HIGH"
    assert r_upper.risk_level == "VERY_HIGH"
    assert r_lower.model_dump() == r_upper.model_dump()


def test_prediction_api_includes_recommendation():
    """
    Test that /api/v1/groundwater/predict automatically includes recommendation in response.
    """
    payload = {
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

    response = client.post("/api/v1/groundwater/predict", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert "recommendation" in data
    assert data["recommendation"] is not None

    rec_data = data["recommendation"]
    assert "risk_level" in rec_data
    assert rec_data["risk_level"] in ("LOW", "MODERATE", "HIGH", "VERY_HIGH")
    assert "groundwater" in rec_data and isinstance(rec_data["groundwater"], list)
    assert "irrigation" in rec_data and isinstance(rec_data["irrigation"], list)
    assert "crop" in rec_data and isinstance(rec_data["crop"], list)
    assert "conservation" in rec_data and isinstance(rec_data["conservation"], list)
    assert "summary" in rec_data and isinstance(rec_data["summary"], str)


def test_backward_compatibility_schema_parsing():
    """
    Test that existing clients ignoring the new 'recommendation' field can still parse
    GroundwaterPredictionResponse without errors, and that GroundWaterPredictionResponse
    can be instantiated without recommendation field (optional default=None).
    """
    mock_resp_dict = {
        "prediction": "Safe",
        "class_id": 0,
        "confidence": 0.95,
        "probabilities": {"Safe": 0.95, "Semi-Critical": 0.05, "Critical": 0.0, "Over-Exploited": 0.0},
        "telemetry_source": "database",
        "telemetry_quality": "FULL",
        "fallback_used": False,
        "model_name": "AquaMind_GW_Model_v1.0",
        "model_version": "v1.0",
        "prediction_timestamp": "2026-08-05T10:00:00Z",
        "prediction_duration_ms": 10.0,
        "model": {"name": "AquaMind_GW_Model_v1.0", "version": "v1.0"},
    }

    parsed = GroundwaterPredictionResponse.model_validate(mock_resp_dict)
    assert parsed.prediction == "Safe"
    assert parsed.recommendation is None
