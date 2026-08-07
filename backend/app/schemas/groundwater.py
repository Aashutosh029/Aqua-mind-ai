import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

class GroundwaterBase(BaseModel):
    district_id: int = Field(...)
    measurement_date: datetime.date = Field(...)
    water_level: float = Field(...)
    source: str = Field(...)

class GroundwaterCreate(GroundwaterBase):
    pass

class GroundwaterUpdate(BaseModel):
    district_id: Optional[int] = Field(default=None)
    measurement_date: Optional[datetime.date] = Field(default=None)
    water_level: Optional[float] = Field(default=None)
    source: Optional[str] = Field(default=None)

class GroundwaterResponse(GroundwaterBase):
    id: int
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class GroundwaterAnalyticsResponse(BaseModel):
    depth_meters: float
    previous_year_average: Optional[float] = None
    current_year_average: Optional[float] = None
    difference: Optional[float] = None
    trend: Optional[str] = None
    fluctuation_rate: float
    critical_level: str
    last_updated: datetime.date
    source: Optional[str] = None

class GroundwaterTrendResponse(BaseModel):
    period: str
    water_level: float
    extraction_volume_m3: Optional[float] = None
    recharge_rate_m3: Optional[float] = None

class StatewideOverviewResponse(BaseModel):
    districts: int
    stations: int
    overall_trend: str
    deepest_district: str
    shallowest_district: str
    average_groundwater_level: float

class DistrictSummaryResponse(BaseModel):
    district: str
    groundwater_status: str
    median_level: float
    mean_level: float
    latest_level: Optional[float] = None
    trend: str
    stability: str
    confidence: str
    warning: bool

class SeasonalRechargeResponse(BaseModel):
    pre_monsoon: float
    post_monsoon: float
    seasonal_recharge: float

class MLReadinessResponse(BaseModel):
    coverage: float
    years_available: int
    observation_count: int
    confidence: str
    ml_ready: bool

class StatewideInsightsResponse(BaseModel):
    deepest_district: str
    shallowest_district: str
    highest_variability: str
    overall_trend: str
    application_ready: bool
