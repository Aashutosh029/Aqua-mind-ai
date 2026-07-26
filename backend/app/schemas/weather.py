import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class WeatherBase(BaseModel):
    district_id: int = Field(...)
    date: datetime.date = Field(...)
    temperature: float = Field(...)
    feels_like: Optional[float] = Field(None)
    humidity: float = Field(..., ge=0, le=100)
    pressure: Optional[float] = Field(None)
    rainfall: float = Field(..., ge=0)
    wind_speed: float = Field(...)
    wind_unit: Optional[str] = Field("m/s")
    visibility: Optional[float] = Field(None)
    cloud_cover: Optional[float] = Field(None)
    weather_main: Optional[str] = Field(None)
    weather_description: Optional[str] = Field(None)
    icon: Optional[str] = Field(None)


class WeatherCreate(WeatherBase):
    pass


class WeatherUpdate(BaseModel):
    district_id: Optional[int] = None
    date: Optional[datetime.date] = None
    temperature: Optional[float] = None
    feels_like: Optional[float] = None
    humidity: Optional[float] = Field(default=None, ge=0, le=100)
    pressure: Optional[float] = None
    rainfall: Optional[float] = Field(default=None, ge=0)
    wind_speed: Optional[float] = None
    wind_unit: Optional[str] = None
    visibility: Optional[float] = None
    cloud_cover: Optional[float] = None
    weather_main: Optional[str] = None
    weather_description: Optional[str] = None
    icon: Optional[str] = None


class WeatherResponse(WeatherBase):
    id: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)