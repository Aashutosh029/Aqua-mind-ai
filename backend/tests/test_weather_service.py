import os

os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret")
os.environ.setdefault("JWT_REFRESH_SECRET", "test-refresh-secret")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("SMTP_HOST", "localhost")
os.environ.setdefault("SMTP_PORT", "587")
os.environ.setdefault("SMTP_USERNAME", "test")
os.environ.setdefault("SMTP_PASSWORD", "test")
os.environ.setdefault("SMTP_FROM_EMAIL", "test@example.com")
os.environ.setdefault("OPENWEATHER_API_KEY", "test-api-key")

import pytest

from app.services import weather_service as weather_service_module


@pytest.mark.asyncio
async def test_fetch_live_weather_returns_none_for_unavailable_metrics(monkeypatch):
    async def fake_get_live_weather(city_name: str):
        return {
            "main": {},
            "wind": {},
            "rain": {},
            "weather": [],
            "dt": 0,
            "clouds": {},
            "visibility": 0,
        }

    monkeypatch.setattr(weather_service_module.open_weather_client, "get_live_weather", fake_get_live_weather)

    result = await weather_service_module.weather_service.fetch_live_weather("Jaipur")

    assert result["temperature"] is None
    assert result["feels_like"] is None
    assert result["humidity"] is None
    assert result["pressure"] is None
    assert result["wind_speed"] is None
    assert result["rainfall"] == 0.0
    assert result["visibility"] is None
    assert result["cloud_cover"] is None
    assert result["weather_main"] == ""
    assert result["weather_description"] == ""
    assert result["icon"] == ""


@pytest.mark.asyncio
async def test_sync_weather_raises_error_on_api_failure(monkeypatch):
    async def fake_failing_coords(lat, lon):
        from app.core.exceptions import WeatherIntegrationError
        raise WeatherIntegrationError("API connection failed", status_code=502)

    monkeypatch.setattr(weather_service_module.open_weather_client, "get_live_weather_by_coords", fake_failing_coords)

    class MockDistrict:
        id = 999
        district_name = "TestDistrict"
        latitude = 26.0
        longitude = 75.0

    class MockDB:
        async def execute(self, stmt):
            class MockRes:
                def scalar_one_or_none(self):
                    return None
            return MockRes()

    from app.core.exceptions import WeatherIntegrationError
    with pytest.raises(WeatherIntegrationError) as exc_info:
        await weather_service_module.weather_service.sync_weather_for_district(MockDB(), MockDistrict())

    assert exc_info.value.status_code == 502

