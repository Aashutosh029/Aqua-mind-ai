"""
Tests for Groundwater Prediction API endpoints (Phase 5.1 Simplified Payload & Automated Feature Engineering).
Includes regression parity checks to ensure API predictions match direct model pipeline execution.
"""

from fastapi.testclient import TestClient
import pandas as pd
from app.main import app
from app.ml.model_loader import ModelLoader
from app.ml.groundwater_feature_engineer import GroundwaterFeatureEngineer
from app.services.groundwater_prediction_service import groundwater_prediction_service

client = TestClient(app)


def test_training_parity():
    """
    Ensures the API prediction remains identical to the
    direct model prediction for a fixed historical sample.
    Guards against future regressions in feature engineering or preprocessing.
    """
    groundwater_prediction_service.ensure_model_loaded()

    # Fixed historical sample input
    sample = {
        "district": "Nagaur",
        "station": "RJGW_0025",
        "data_acquisition_time": "01-05-2020 08:00"
    }

    # 1. Direct model prediction
    artifacts = ModelLoader.load_groundwater_model()
    model = artifacts["model"]
    prep = artifacts.get("preprocessor")

    dt = GroundwaterFeatureEngineer.parse_acquisition_datetime(sample.get("data_acquisition_time"))
    raw_sample = {
        "district": "Nagaur",
        "district_lgd_code": 107,
        "station": "RJGW_0025",
        "tehsil": "NAGAUR",
        "block": "NAGAUR",
        "village": "Nagaur",
        "latitude": 27.20,
        "longitude": 73.74,
        "year": float(dt.year),
        "month": float(dt.month),
    }

    df = pd.DataFrame([raw_sample])
    if prep is not None:
        df_trans = prep.transform(df)
        direct_prediction = float(model.predict(df_trans)[0])
    else:
        direct_prediction = float(model.predict(df)[0])

    # 2. FastAPI endpoint prediction via TestClient
    response = client.post("/api/v1/groundwater/predict", json=sample)
    assert response.status_code == 200
    api_prediction = response.json()["predicted_groundwater_level"]

    # 3. Assert predictions differ by no more than tiny tolerance
    assert abs(direct_prediction - round(api_prediction, 4)) <= 1e-4


def test_simplified_groundwater_prediction_payload():
    """
    Test groundwater prediction using a simplified client payload with natural real-world fields only.
    No ML-engineered features (lags, rolling averages, spatial clusters) are sent by client.
    Expected: HTTP 200 with successful predicted depth.
    """
    payload = {
        "district": "Nagaur",
        "station": "RJGW_0025",
        "tehsil": "NAGAUR",
        "block": "NAGAUR",
        "village": "Nagaur",
        "latitude": 27.2,
        "longitude": 73.7,
        "data_acquisition_time": "01-05-2020 08:00"
    }
    response = client.post("/api/v1/groundwater/predict", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert "predicted_groundwater_level" in data
    assert "model_name" in data
    assert "prediction_timestamp" in data
    assert "status" in data
    assert "message" in data

    assert data["status"] == "success"
    assert isinstance(data["predicted_groundwater_level"], float)
    assert data["predicted_groundwater_level"] > 0.0


def test_groundwater_prediction_minimal_district_only():
    """
    Test groundwater prediction providing only district name.
    Expected: HTTP 200 with automated feature engineering applied.
    """
    payload = {
        "district": "Bikaner"
    }
    response = client.post("/api/v1/groundwater/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert isinstance(data["predicted_groundwater_level"], float)


def test_groundwater_prediction_missing_district():
    """
    Test groundwater prediction when mandatory district field is missing.
    Expected: HTTP 422 validation error.
    """
    payload = {
        "station": "RJGW_0025"
    }
    response = client.post("/api/v1/groundwater/predict", json=payload)
    assert response.status_code == 422


def test_groundwater_prediction_invalid_json():
    """
    Test groundwater prediction with malformed JSON body.
    Expected: HTTP 422 due to JSON parsing/validation error.
    """
    headers = {"Content-Type": "application/json"}
    response = client.post("/api/v1/groundwater/predict", content="invalid-json-body", headers=headers)
    assert response.status_code == 422


def test_crop_prediction_still_functional():
    """
    Verify existing crop prediction route remains 100% functional and unimpacted.
    Expected: HTTP 200 with valid prediction response.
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


def test_existing_groundwater_overview_endpoint():
    """
    Verify existing GET /api/v1/groundwater/overview route remains functional.
    Expected: HTTP 200 with statewide overview data.
    """
    response = client.get("/api/v1/groundwater/overview")
    assert response.status_code == 200
    data = response.json()
    assert "districts" in data
    assert data["districts"] == 33
