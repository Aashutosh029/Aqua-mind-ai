"""
Unit tests for Recommendation API Router.

Verifies route registration, input serialization/validation, proper HTTP status codes,
and error handling using FastAPI TestClient and service layer mocks.
"""

from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.schemas.recommendation import RecommendationResponse
from app.services.recommendation_service import RecommendationServiceError

client = TestClient(app)


@pytest.fixture
def mock_recommendation_response():
    # Return a minimal valid dict matching RecommendationResponse structure
    return {
        "district": {
            "id": 1,
            "district_name": "Jaipur",
            "state": "Rajasthan",
            "latitude": 26.9124,
            "longitude": 75.7873,
            "created_at": "2026-07-22T00:00:00Z",
            "updated_at": "2026-07-22T00:00:00Z"
        },
        "recommendations": [
            {
                "crop_name": "rice",
                "suitability_score": 0.85,
                "reasons": ["Expected rainfall is sufficient"]
            }
        ],
        "water_management": {
            "groundwater_status": "Semi-Critical",
            "irrigation_required": True,
            "irrigation_strategy": "Sprinkler irrigation recommended",
            "predicted_water_deficit": 320.0
        },
        "alerts": [],
        "weather_context": None,
        "groundwater_context": None,
        "generated_at": "2026-07-22T00:00:00Z"
    }


def test_get_recommendations_status_placeholder():
    """Verify that the GET placeholder route is still available."""
    response = client.get("/api/v1/recommendations/")
    assert response.status_code == 200
    assert response.json() == {"message": "Coming Soon"}


@patch("app.api.recommendation.recommendation_service")
def test_post_recommendations_success(mock_service, mock_recommendation_response):
    """Test generating recommendations successfully via POST."""
    # Configure mock service to return a valid schema instance
    mock_service.generate_recommendations = AsyncMock(
        return_value=RecommendationResponse.model_validate(mock_recommendation_response)
    )

    payload = {
        "district_id": 1,
        "season": "Kharif",
        "soil_nitrogen": 90.0,
        "soil_ph": 6.5
    }

    response = client.post("/api/v1/recommendations", json=payload)
    assert response.status_code == 200
    
    data = response.json()
    assert data["district"]["district_name"] == "Jaipur"
    assert len(data["recommendations"]) == 1
    assert data["recommendations"][0]["crop_name"] == "rice"
    assert data["water_management"]["groundwater_status"] == "Semi-Critical"
    assert data["water_management"]["predicted_water_deficit"] == 320.0


@patch("app.api.recommendation.recommendation_service")
def test_post_recommendations_service_error(mock_service):
    """Test that a District not found RecommendationServiceError results in HTTP 404."""
    mock_service.generate_recommendations = AsyncMock(
        side_effect=RecommendationServiceError("District with ID 99 not found.")
    )

    payload = {"district_id": 99}
    response = client.post("/api/v1/recommendations", json=payload)
    
    assert response.status_code == 404
    data = response.json()
    assert data["success"] is False
    assert data["message"] == "District with ID 99 not found."
    assert data["error"] == "HTTPException"


@patch("app.api.recommendation.recommendation_service")
def test_post_recommendations_model_load_error(mock_service):
    """Test that a Model loading failure RecommendationServiceError results in HTTP 500."""
    mock_service.generate_recommendations = AsyncMock(
        side_effect=RecommendationServiceError("Model loading failure: File missing.")
    )

    payload = {"district_id": 1}
    response = client.post("/api/v1/recommendations", json=payload)
    
    assert response.status_code == 500
    data = response.json()
    assert data["success"] is False
    assert data["message"] == "Model loading failure: File missing."
    assert data["error"] == "HTTPException"



@patch("app.api.recommendation.recommendation_service")
def test_post_recommendations_internal_error(mock_service):
    """Test that an unexpected error results in HTTP 500 with global unhandled format."""
    mock_service.generate_recommendations = AsyncMock(
        side_effect=Exception("Database connection timeout")
    )

    payload = {"district_id": 1}
    response = client.post("/api/v1/recommendations", json=payload)
    
    assert response.status_code == 500
    data = response.json()
    assert data["success"] is False
    assert data["message"] == "An internal error occurred while generating recommendations."
    assert data["error"] == "HTTPException"


def test_post_recommendations_invalid_request_body():
    """Test that invalid request body fields result in HTTP 422 validation error."""
    # district_id is required and must be gt 0
    payload = {
        "district_id": -5
    }
    response = client.post("/api/v1/recommendations", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error"] == "ValidationError"


def test_post_recommendations_invalid_types():
    """Test that sending invalid data types (e.g. string for district_id) results in validation error."""
    payload = {
        "district_id": "not-an-integer",
        "soil_nitrogen": "not-a-float"
    }
    response = client.post("/api/v1/recommendations", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error"] == "ValidationError"
    assert "district_id" in data["message"]

