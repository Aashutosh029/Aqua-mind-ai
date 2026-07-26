"""
Weather Intelligence Telemetry and Forecast Schemas for AquaMind AI Frontend.
Declares structures for atmospheric measurements and multi-day predictions.
"""
from pydantic import BaseModel, Field
from typing import List


class WeatherTelemetry(BaseModel):
    """Real-time environmental telemetry metrics."""
    temperature: float = Field(..., description="Temperature in degrees Celsius")
    humidity: float = Field(..., description="Relative humidity in percentage", ge=0.0, le=100.0)
    rainfall: float = Field(..., description="Precipitation/rainfall level in mm", ge=0.0)
    wind_speed: float = Field(..., description="Wind speed velocity in km/h", ge=0.0)
    alerts: List[str] = Field(default=[], description="Active weather warning alerts")


class DailyForecast(BaseModel):
    """Weather predictions for a single forecast day."""
    date: str = Field(..., description="Forecast date (ISO 8601 formatted)")
    temp_min: float = Field(..., description="Estimated minimum temperature")
    temp_max: float = Field(..., description="Estimated maximum temperature")
    rainfall_probability: float = Field(..., description="Precipitation risk probability (percentage)", ge=0.0, le=100.0)
    condition: str = Field(..., description="Summary description of forecast condition (e.g., 'Sunny')")


class WeatherForecastResponse(BaseModel):
    """Aggregate multi-day forecast wrapper."""
    district_id: int = Field(..., description="Identified region code")
    forecasts: List[DailyForecast] = Field(..., description="Sequential daily forecasts list")
