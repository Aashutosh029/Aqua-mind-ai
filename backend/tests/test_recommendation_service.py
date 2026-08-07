"""
Unit tests for RecommendationService.

Verifies database retrieval, custom overrides behavior, prediction orchestrating,
water management advice, environmental alert generation, graceful fallbacks, and error conditions.
"""

import datetime
from unittest.mock import AsyncMock, patch
import pytest

from app.models.crop import Crop
from app.models.district import District
from app.models.groundwater import Groundwater
from app.models.weather import Weather

from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.services.recommendation_service import (
    RecommendationService,
    RecommendationServiceError,
)


class MockResult:
    """Helper to mock SQLAlchemy execute().scalars() / scalar_one_or_none() result chain."""
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


@pytest.fixture
def mock_district():
    return District(
        id=1,
        district_name="Jaipur",
        state="Rajasthan",
        latitude=26.9124,
        longitude=75.7873,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc),
    )


@pytest.fixture
def mock_weather():
    return Weather(
        id=1,
        district_id=1,
        date=datetime.date.today(),
        temperature=30.0,
        humidity=60.0,
        rainfall=80.0,
        wind_speed=12.0,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc),
    )


@pytest.fixture
def mock_groundwater():
    return Groundwater(
        id=1,
        district_id=1,
        measurement_date=datetime.date.today(),
        water_level=-12.5,
        source="Observation Well",
        created_at=datetime.datetime.now(datetime.timezone.utc),
    )


@pytest.fixture
def mock_crop():
    return Crop(
        id=1,
        crop_name="rice",
        season="Kharif",
        water_requirement=400.0,
        created_at=datetime.datetime.now(datetime.timezone.utc),
        updated_at=datetime.datetime.now(datetime.timezone.utc),
    )


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_happy_path(
    mock_pred_service, mock_weather_service, mock_gw_service,
    mock_district, mock_weather, mock_groundwater, mock_crop
):
    """Test standard recommendation generation resolving all details from services and DB."""
    # Configure mock prediction result
    mock_pred_service.predictor.predict_single.return_value = {
        "prediction": "rice",
        "confidence": 0.85,
        "probabilities_dict": {"rice": 0.85, "wheat": 0.15},
    }

    # Configure mocked services with AsyncMocks
    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[mock_weather])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[mock_groundwater])

    db_session = AsyncMock()
    # Query order: 1. District, 2. Crop (rice), 3. Crop (wheat)
    db_session.execute.side_effect = [
        MockResult(mock_district),
        MockResult(mock_crop),
        MockResult(None),  # no wheat details in db
    ]

    service = RecommendationService()
    request = RecommendationRequest(district_id=1, region="DEVELOPER")

    response = await service.generate_recommendations(db_session, request)

    assert isinstance(response, RecommendationResponse)
    assert response.district.district_name == "Jaipur"
    assert response.weather_context.temperature == 30.0
    assert response.groundwater_context.water_level == -12.5
    assert len(response.recommendations) == 2
    assert response.recommendations[0].crop_name == "rice"
    assert response.recommendations[0].crop_details.season == "Kharif"
    assert response.water_management.groundwater_status == "Semi-Critical"
    assert response.water_management.irrigation_required is True
    # Deficit = max(0.0, 400.0 (rice req) - 80.0 (weather rain)) = 320.0
    assert response.water_management.predicted_water_deficit == 320.0
    # Alerts: 1. Water deficit alert (rainfall < 100)
    assert len(response.alerts) == 1
    assert response.alerts[0].alert_type == "Water Deficit Alert"


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_with_overrides(
    mock_pred_service, mock_weather_service, mock_gw_service, mock_district
):
    """Test that overrides bypass weather and groundwater queries and are used for calculation."""
    mock_pred_service.predictor.predict_single.return_value = {
        "prediction": "maize",
        "confidence": 0.90,
    }

    mock_weather_service.get_weather_by_district = AsyncMock()
    mock_gw_service.get_groundwater_by_district = AsyncMock()

    db_session = AsyncMock()
    # Query order: Only District and Crop should be fetched.
    db_session.execute.side_effect = [
        MockResult(mock_district),
        MockResult(None),  # Crop lookup
    ]

    service = RecommendationService()
    request = RecommendationRequest(
        district_id=1,
        temperature_override=25.0,
        humidity_override=50.0,
        rainfall_override=250.0,
        water_level_override=-35.0,  # Over-exploited
        soil_nitrogen=100.0,
        soil_ph=5.0,  # Acidic
    )

    response = await service.generate_recommendations(db_session, request)

    # Verify services are not called because of overrides
    mock_weather_service.get_weather_by_district.assert_not_called()
    mock_gw_service.get_groundwater_by_district.assert_not_called()

    assert response.weather_context is None
    assert response.groundwater_context is None
    assert response.water_management.groundwater_status == "Over-Exploited"
    assert response.water_management.predicted_water_deficit == 150.0  # max(0, 400 - 250)


    # Alerts: 1. Over-exploited groundwater, 2. Acidic soil
    alert_types = [a.alert_type for a in response.alerts]
    assert "Groundwater Depletion" in alert_types
    assert "Acidic Soil Warning" in alert_types


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_graceful_fallbacks(
    mock_pred_service, mock_weather_service, mock_gw_service, mock_district
):
    """Test that missing environmental DB data triggers graceful fallbacks and warning alerts."""
    mock_pred_service.predictor.predict_single.return_value = {
        "prediction": "rice",
        "confidence": 0.85,
    }

    # Empty responses from services
    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[])

    db_session = AsyncMock()
    db_session.execute.side_effect = [
        MockResult(mock_district),
        MockResult(None),  # Crop lookup
    ]

    service = RecommendationService()
    request = RecommendationRequest(district_id=1)

    response = await service.generate_recommendations(db_session, request)

    assert response.weather_context is None
    assert response.groundwater_context is None
    assert response.water_management.groundwater_status == "Semi-Critical"  # -10.0m fallback is Semi-Critical
    
    # Alerts: 1. Weather fallback alert, 2. Groundwater fallback alert
    alert_types = [a.alert_type for a in response.alerts]
    assert alert_types.count("Environmental Data Warning") == 2


@pytest.mark.anyio
async def test_generate_recommendations_invalid_district():
    """Test that exception is raised if district does not exist."""
    db_session = AsyncMock()
    db_session.execute.return_value = MockResult(None)

    service = RecommendationService()
    request = RecommendationRequest(district_id=99)

    with pytest.raises(RecommendationServiceError) as excinfo:
        await service.generate_recommendations(db_session, request)
    assert "District with ID 99 not found" in str(excinfo.value)


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_model_not_loaded(
    mock_pred_service, mock_weather_service, mock_gw_service, mock_district, mock_weather, mock_groundwater
):
    """Test ModelNotLoadedError mapping to Model loading failure."""
    from app.ml.predictor import ModelNotLoadedError
    
    mock_pred_service.predictor.predict_single.side_effect = ModelNotLoadedError("Model not loaded on disk")
    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[mock_weather])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[mock_groundwater])

    db_session = AsyncMock()
    db_session.execute.return_value = MockResult(mock_district)

    service = RecommendationService()
    request = RecommendationRequest(district_id=1)

    with pytest.raises(RecommendationServiceError) as excinfo:
        await service.generate_recommendations(db_session, request)
    assert "Model loading failure: Model not loaded on disk" in str(excinfo.value)


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_invalid_input_data(
    mock_pred_service, mock_weather_service, mock_gw_service, mock_district, mock_weather, mock_groundwater
):
    """Test InvalidInputDataError mapping to Invalid inputs."""
    from app.ml.predictor import InvalidInputDataError
    
    mock_pred_service.predictor.predict_single.side_effect = InvalidInputDataError("Missing feature 'n'")
    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[mock_weather])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[mock_groundwater])

    db_session = AsyncMock()
    db_session.execute.return_value = MockResult(mock_district)

    service = RecommendationService()
    request = RecommendationRequest(district_id=1)

    with pytest.raises(RecommendationServiceError) as excinfo:
        await service.generate_recommendations(db_session, request)
    assert "Invalid inputs: Missing feature 'n'" in str(excinfo.value)


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_predictor_error(
    mock_pred_service, mock_weather_service, mock_gw_service, mock_district, mock_weather, mock_groundwater
):
    """Test PredictorError mapping to Prediction failed."""
    from app.ml.predictor import PredictorError
    
    mock_pred_service.predictor.predict_single.side_effect = PredictorError("Inference failed")
    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[mock_weather])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[mock_groundwater])

    db_session = AsyncMock()
    db_session.execute.return_value = MockResult(mock_district)

    service = RecommendationService()
    request = RecommendationRequest(district_id=1)

    with pytest.raises(RecommendationServiceError) as excinfo:
        await service.generate_recommendations(db_session, request)
    assert "Prediction failed: Inference failed" in str(excinfo.value)


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_with_season_filter_match(
    mock_pred_service, mock_weather_service, mock_gw_service,
    mock_district, mock_weather, mock_groundwater, mock_crop
):
    """Test that a crop is recommended when it matches the requested season filter."""
    mock_pred_service.predictor.predict_single.return_value = {
        "prediction": "rice",
        "confidence": 0.90,
    }

    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[mock_weather])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[mock_groundwater])

    db_session = AsyncMock()
    # Query order: 1. District, 2. Crop (rice)
    db_session.execute.side_effect = [
        MockResult(mock_district),
        MockResult(mock_crop),
    ]

    service = RecommendationService()
    # Request Kharif with DEVELOPER region to allow rice
    request = RecommendationRequest(district_id=1, season="Kharif", region="DEVELOPER")

    response = await service.generate_recommendations(db_session, request)
    assert len(response.recommendations) == 1
    assert response.recommendations[0].crop_name == "rice"


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_with_season_filter_mismatch(
    mock_pred_service, mock_weather_service, mock_gw_service,
    mock_district, mock_weather, mock_groundwater, mock_crop
):
    """Test that a crop is filtered out when it does not match the requested season filter."""
    mock_pred_service.predictor.predict_single.return_value = {
        "prediction": "rice",
        "confidence": 0.90,
    }

    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[mock_weather])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[mock_groundwater])

    db_session = AsyncMock()
    # Query order: 1. District, 2. Crop (rice)
    db_session.execute.side_effect = [
        MockResult(mock_district),
        MockResult(mock_crop),
    ]

    service = RecommendationService()
    # Request Rabi, crop is Kharif -> mismatch
    request = RecommendationRequest(district_id=1, season="Rabi")

    response = await service.generate_recommendations(db_session, request)
    assert len(response.recommendations) == 0


@pytest.mark.anyio
@patch("app.services.recommendation_service.groundwater_service")
@patch("app.services.recommendation_service.weather_service")
@patch("app.services.recommendation_service.crop_prediction_service")
async def test_generate_recommendations_partial_overrides(
    mock_pred_service, mock_weather_service, mock_gw_service,
    mock_district, mock_weather, mock_groundwater, mock_crop
):
    """Test that partial overrides still cause missing parameters to be resolved from database services."""
    mock_pred_service.predictor.predict_single.return_value = {
        "prediction": "rice",
        "confidence": 0.90,
    }

    mock_weather_service.get_weather_by_district = AsyncMock(return_value=[mock_weather])
    mock_gw_service.get_groundwater_by_district = AsyncMock(return_value=[mock_groundwater])

    db_session = AsyncMock()
    # Query order: 1. District, 2. Crop (rice)
    db_session.execute.side_effect = [
        MockResult(mock_district),
        MockResult(mock_crop),
    ]

    service = RecommendationService()
    # Override only temperature_override; humidity and rainfall should still be queried
    request = RecommendationRequest(
        district_id=1,
        temperature_override=18.0
    )

    response = await service.generate_recommendations(db_session, request)
    
    # Assert services were called because other weather values and groundwater values were missing
    mock_weather_service.get_weather_by_district.assert_called_once()
    mock_gw_service.get_groundwater_by_district.assert_called_once()

    assert response.weather_context.humidity == 60.0  # from mock_weather
    assert response.weather_context.temperature == 30.0  # from mock_weather (context contains database values)
    # The actual values passed to prediction had temperature 18.0. Since prediction was mocked, 
    # we just verify that it completed and queried database for the other metrics.


