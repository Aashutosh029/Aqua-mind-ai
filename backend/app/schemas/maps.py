from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class MapSummaryItem(BaseModel):
    district_id: int
    district_name: str
    latitude: Optional[float]
    longitude: Optional[float]
    
    # Weather
    temperature: Optional[float] = None
    weather_condition: Optional[str] = None
    humidity: Optional[float] = None
    rainfall: Optional[float] = None
    wind_speed: Optional[float] = None
    pressure: Optional[float] = None
    
    # Groundwater
    groundwater_depth: Optional[float] = None
    groundwater_status: Optional[str] = None
    groundwater_trend: Optional[float] = None
    groundwater_date: Optional[str] = None
    
    # Crop Rec
    recommended_crop: Optional[str] = None
    confidence_score: Optional[float] = None

class MapSummaryResponse(BaseModel):
    districts: List[MapSummaryItem]
