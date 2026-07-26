"""
Tests for the Crop Prediction API and Health Check endpoints.
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    """
    Test the health check endpoint.
    Expected: HTTP 200 with status 'healthy'.
    """
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["application"] == "AquaMind AI"


def test_valid_crop_prediction():
    """
    Test crop prediction with valid input parameters.
    Expected: HTTP 200 with prediction and confidence fields in response.
    """
    payload = {
        "n": 90.0,
        "p": 42.0,
        "k": 43.0,
        "temperature": 20.88,
        "humidity": 82.0,
        "ph": 6.5,
        "rainfall": 202.94
    }
    response = client.post("/api/crop/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "prediction" in data
    assert "confidence" in data
    assert isinstance(data["prediction"], str)
    assert isinstance(data["confidence"], float)


def test_crop_prediction_missing_field():
    """
    Test crop prediction when a required field is missing.
    Expected: HTTP 422 due to validation error.
    """
    payload = {
        "p": 42.0,
        "k": 43.0,
        "temperature": 20.88,
        "humidity": 82.0,
        "ph": 6.5,
        "rainfall": 202.94
    }
    response = client.post("/api/crop/predict", json=payload)
    assert response.status_code == 422


def test_crop_prediction_invalid_numeric_values_humidity():
    """
    Test crop prediction with an out-of-range humidity value.
    Expected: HTTP 422 due to validation error (humidity > 100.0).
    """
    payload = {
        "n": 90.0,
        "p": 42.0,
        "k": 43.0,
        "temperature": 20.88,
        "humidity": 150.0,
        "ph": 6.5,
        "rainfall": 202.94
    }
    response = client.post("/api/crop/predict", json=payload)
    assert response.status_code == 422


def test_crop_prediction_invalid_numeric_values_nitrogen():
    """
    Test crop prediction with an out-of-range nitrogen value.
    Expected: HTTP 422 due to validation error (n < 0.0).
    """
    payload = {
        "n": -10.0,
        "p": 42.0,
        "k": 43.0,
        "temperature": 20.88,
        "humidity": 82.0,
        "ph": 6.5,
        "rainfall": 202.94
    }
    response = client.post("/api/crop/predict", json=payload)
    assert response.status_code == 422


def test_crop_prediction_invalid_json():
    """
    Test crop prediction with malformed JSON body.
    Expected: HTTP 422 due to JSON parsing/validation error.
    """
    headers = {"Content-Type": "application/json"}
    response = client.post("/api/crop/predict", content="invalid-json-body", headers=headers)
    assert response.status_code == 422


def test_crop_prediction_wrong_data_type():
    """
    Test crop prediction with string value instead of numeric value for a field.
    Expected: HTTP 422 due to type validation error.
    """
    payload = {
        "n": "abc",
        "p": 42.0,
        "k": 43.0,
        "temperature": 20.88,
        "humidity": 82.0,
        "ph": 6.5,
        "rainfall": 202.94
    }
    response = client.post("/api/crop/predict", json=payload)
    assert response.status_code == 422
