"""
Groundwater Analytics and Depletion Schemas for AquaMind AI Frontend.
Declares models representing water depth, trends, and risk indices.
"""
from pydantic import BaseModel, Field
from typing import List


class GroundwaterReading(BaseModel):
    """Sub-surface aquifer depth parameters."""
    depth_meters: float = Field(..., description="Active groundwater depth level in meters", ge=0.0)
    fluctuation_rate: float = Field(..., description="Annual fluctuation trend comparison in meters")
    critical_level: str = Field(..., description="Risk tier classification (e.g. 'Safe', 'Critical')")
    last_updated: str = Field(..., description="Reading update date (ISO 8601 formatted)")


class YearlyExtractionTrend(BaseModel):
    """Annual groundwater extraction statistics."""
    year: int = Field(..., description="Target year index")
    extraction_volume_m3: float = Field(..., description="Volume extracted in cubic meters", ge=0.0)
    recharge_rate_m3: float = Field(..., description="Volume recharged back in cubic meters", ge=0.0)


class GroundwaterTrendsResponse(BaseModel):
    """Aquifer historical records payload."""
    district_id: int = Field(..., description="Target region id code")
    readings_history: List[GroundwaterReading] = Field(default=[], description="Historical readings timeline")
    extraction_trends: List[YearlyExtractionTrend] = Field(default=[], description="Annual extraction volumes lists")
