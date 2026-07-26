"""
Tests for Recommendation Engine Schemas.

Verifies validation constraints, default values, and serialization/deserialization
of RecommendationRequest, RecommendationResponse, and nested models.
"""

import datetime
from pydantic import ValidationError
import pytest

from app.schemas.recommendation import (
    RecommendationRequest,
    RecommendationResponse,
    CropRecommendation,
    WaterManagementAdvice,
    EnvironmentalAlert,
)
from app.schemas.crop import CropResponse
from app.schemas.district import DistrictResponse
from app.schemas.weather import WeatherResponse
from app.schemas.groundwater import GroundwaterResponse


def test_valid_recommendation_request_minimal():
    """Test creating a request with only the required fields."""
    req = RecommendationRequest(district_id=1)
    assert req.district_id == 1
    assert req.season is None
    assert req.soil_nitrogen is None
    assert req.additional_filters == {}


def test_valid_recommendation_request_full():
    """Test creating a request with all optional and override fields."""
    req = RecommendationRequest(
        district_id=5,
        season="Rabi",
        soil_nitrogen=85.5,
        soil_phosphorus=35.0,
        soil_potassium=40.2,
        soil_ph=6.8,
        temperature_override=24.5,
        humidity_override=65.0,
        rainfall_override=120.5,
        water_level_override=-10.5,
        additional_filters={"min_score": 0.8}
    )
    assert req.district_id == 5
    assert req.season == "Rabi"
    assert req.soil_nitrogen == 85.5
    assert req.soil_ph == 6.8
    assert req.temperature_override == 24.5
    assert req.humidity_override == 65.0
    assert req.rainfall_override == 120.5
    assert req.water_level_override == -10.5
    assert req.additional_filters == {"min_score": 0.8}


def test_invalid_recommendation_request_district_id():
    """Test that district_id must be greater than 0."""
    with pytest.raises(ValidationError) as excinfo:
        RecommendationRequest(district_id=0)
    assert "district_id" in str(excinfo.value)


def test_invalid_recommendation_request_soil_metrics():
    """Test soil parameters validation (must be non-negative, pH between 0 and 14)."""
    with pytest.raises(ValidationError) as excinfo:
        RecommendationRequest(district_id=1, soil_nitrogen=-1.0)
    assert "soil_nitrogen" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        RecommendationRequest(district_id=1, soil_ph=15.0)
    assert "soil_ph" in str(excinfo.value)


def test_invalid_recommendation_request_humidity():
    """Test that humidity override must be between 0 and 100."""
    with pytest.raises(ValidationError) as excinfo:
        RecommendationRequest(district_id=1, humidity_override=105.0)
    assert "humidity_override" in str(excinfo.value)


def test_invalid_recommendation_request_rainfall():
    """Test that rainfall override must be non-negative."""
    with pytest.raises(ValidationError) as excinfo:
        RecommendationRequest(district_id=1, rainfall_override=-5.0)
    assert "rainfall_override" in str(excinfo.value)


def test_valid_crop_recommendation():
    """Test CropRecommendation nested model validation."""
    crop_details = CropResponse(
        id=10,
        crop_name="wheat",
        season="Rabi",
        water_requirement=350.0,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc)
    )
    rec = CropRecommendation(
        crop_name="wheat",
        suitability_score=0.95,
        crop_details=crop_details,
        reasons=["High potassium match", "Optimal temperature range"]
    )
    assert rec.crop_name == "wheat"
    assert rec.suitability_score == 0.95
    assert rec.crop_details.id == 10
    assert len(rec.reasons) == 2


def test_invalid_crop_recommendation_suitability_score():
    """Test CropRecommendation suitability validation."""
    with pytest.raises(ValidationError) as excinfo:
        CropRecommendation(crop_name="maize", suitability_score=1.5)
    assert "suitability_score" in str(excinfo.value)


def test_valid_recommendation_response():
    """Test creating a full RecommendationResponse containing all sub-models."""
    district_data = DistrictResponse(
        id=1,
        district_name="Jaipur",
        state="Rajasthan",
        latitude=26.9124,
        longitude=75.7873,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc)
    )
    
    crop_details = CropResponse(
        id=2,
        crop_name="bajra",
        season="Kharif",
        water_requirement=200.0,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc)
    )

    crop_rec = CropRecommendation(
        crop_name="bajra",
        suitability_score=0.88,
        crop_details=crop_details,
        reasons=["Low water requirement suitable for district"]
    )

    water_advice = WaterManagementAdvice(
        groundwater_status="Critical",
        irrigation_required=True,
        irrigation_strategy="Drip irrigation recommended",
        predicted_water_deficit=50.0
    )

    alert = EnvironmentalAlert(
        alert_type="Groundwater Depletion",
        severity="High",
        message="Groundwater levels are dangerously low."
    )

    weather = WeatherResponse(
        id=1,
        district_id=1,
        date=datetime.date.today(),
        temperature=32.5,
        humidity=45.0,
        rainfall=10.0,
        wind_speed=15.0,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc)
    )

    groundwater = GroundwaterResponse(
        id=1,
        district_id=1,
        measurement_date=datetime.date.today(),
        water_level=-15.4,
        source="Observation Well",
        created_at=datetime.datetime.now(datetime.timezone.utc)
    )

    response = RecommendationResponse(
        district=district_data,
        recommendations=[crop_rec],
        water_management=water_advice,
        alerts=[alert],
        weather_context=weather,
        groundwater_context=groundwater
    )

    assert response.district.district_name == "Jaipur"
    assert len(response.recommendations) == 1
    assert response.recommendations[0].crop_name == "bajra"
    assert response.water_management.groundwater_status == "Critical"
    assert response.alerts[0].alert_type == "Groundwater Depletion"
    assert response.weather_context.temperature == 32.5
    assert response.groundwater_context.water_level == -15.4
    assert isinstance(response.generated_at, datetime.datetime)
