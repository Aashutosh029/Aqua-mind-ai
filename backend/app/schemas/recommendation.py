"""
Recommendation Schema Module.

Defines the Pydantic schemas for the Recommendation Engine,
handling input validation and output serialization.
"""

import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.crop import CropResponse
from app.schemas.district import DistrictResponse
from app.schemas.groundwater import GroundwaterResponse
from app.schemas.weather import WeatherResponse


class RecommendationRequest(BaseModel):
    """
    Schema representing the request parameters for the Recommendation Engine.
    Includes the target district ID and optional overrides for soil and environmental parameters.
    """

    district_id: int = Field(
        ...,
        gt=0,
        description="The unique database identifier of the target district.",
        examples=[1]
    )
    region: Optional[str] = Field(
        default="ALL",
        description="Target geographic region for crop eligibility filtering (e.g. 'RAJASTHAN', 'KARNATAKA', 'ALL').",
        examples=["ALL"]
    )
    season: Optional[str] = Field(
        default=None,
        description="Filter crop recommendations by a specific growing season (e.g., 'Any Season', 'Kharif', 'Rabi', 'Zaid', 'Perennial').",
        examples=["Any Season"]
    )
    soil_nitrogen: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Overriding value for soil nitrogen content ratio (mg/kg). If not provided, typical/historical values will be used.",
        examples=[90.0]
    )
    soil_phosphorus: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Overriding value for soil phosphorus content ratio (mg/kg). If not provided, typical/historical values will be used.",
        examples=[42.0]
    )
    soil_potassium: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Overriding value for soil potassium content ratio (mg/kg). If not provided, typical/historical values will be used.",
        examples=[43.0]
    )
    soil_ph: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=14.0,
        description="Overriding value for soil pH (0.0 to 14.0). If not provided, typical/historical values will be used.",
        examples=[6.5]
    )
    temperature_override: Optional[float] = Field(
        default=None,
        description="Override value for ambient temperature in Celsius to simulate hypothetical/real-time conditions.",
        examples=[25.5]
    )
    humidity_override: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Override value for relative humidity percentage (0.0% to 100.0%).",
        examples=[80.0]
    )
    rainfall_override: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Override value for average rainfall in millimeters (mm).",
        examples=[150.0]
    )
    water_level_override: Optional[float] = Field(
        default=None,
        description="Override value for groundwater water level in meters. Typically, negative values represent depth below ground level.",
        examples=[-12.5]
    )
    additional_filters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Dynamic dictionary for extending search parameters (e.g. max water requirement thresholds, specific crop exclusions).",
        examples=[{"max_water_requirement": 500.0}]
    )


class CropRecommendation(BaseModel):
    """
    Schema representing a single crop recommendation recommendation details.
    """

    crop_name: str = Field(
        ...,
        description="The name of the recommended crop.",
        examples=["rice"]
    )
    suitability_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="The suitability/confidence score of the recommendation (0.0 to 1.0).",
        examples=[0.92]
    )
    crop_details: Optional[CropResponse] = Field(
        default=None,
        description="Associated crop model metadata from the database if the crop exists in our catalog."
    )
    reasons: List[str] = Field(
        default_factory=list,
        description="Key justification factors for this recommendation.",
        examples=[["Optimized for high soil potassium levels", "Suited for current hot/dry weather patterns"]]
    )


class WaterManagementAdvice(BaseModel):
    """
    Schema representing water resource management advice for the given recommendation.
    """

    groundwater_status: str = Field(
        ...,
        description="Qualitative assessment of groundwater level safety (e.g., 'Safe', 'Semi-Critical', 'Critical', 'Over-Exploited').",
        examples=["Critical"]
    )
    irrigation_required: bool = Field(
        ...,
        description="Flag indicating if manual irrigation is needed based on rainfall predictions and crop requirements.",
        examples=[True]
    )
    irrigation_strategy: str = Field(
        ...,
        description="Recommended irrigation technique or best practice (e.g., 'Drip Irrigation', 'Flooding', 'Sprinkler').",
        examples=["Drip Irrigation recommended to preserve low groundwater resources."]
    )
    predicted_water_deficit: float = Field(
        ...,
        description="Estimated water deficit in millimeters (mm), computed as crop water requirement minus expected rainfall and available water.",
        examples=[45.2]
    )


class EnvironmentalAlert(BaseModel):
    """
    Schema representing an environmental alert or resource risk warning.
    """

    alert_type: str = Field(
        ...,
        description="The category of the alert (e.g., 'Drought', 'Flood', 'Soil Deficient', 'Acidic Soil', 'Groundwater Depletion').",
        examples=["Groundwater Depletion"]
    )
    severity: str = Field(
        ...,
        description="The severity level of the alert (e.g., 'Low', 'Medium', 'High', 'Critical').",
        examples=["High"]
    )
    message: str = Field(
        ...,
        description="Detailed description of the alert and recommended mitigation actions.",
        examples=["Groundwater levels in this district have fallen below critical thresholds. Minimize heavy-irrigation crops."]
    )


class RecommendationResponse(BaseModel):
    """
    Schema representing the complete output response from the Recommendation Engine.
    """

    district: Optional[DistrictResponse] = Field(
        default=None,
        description="The district details retrieved from the database or context."
    )
    recommendations: List[CropRecommendation] = Field(
        ...,
        description="List of crop recommendations sorted in descending order of suitability."
    )
    water_management: WaterManagementAdvice = Field(
        ...,
        description="Water management and irrigation advisory details."
    )
    alerts: List[EnvironmentalAlert] = Field(
        default_factory=list,
        description="Active warnings and environmental risk alerts for the target district."
    )
    weather_context: Optional[WeatherResponse] = Field(
        default=None,
        description="The weather data context used to calculate the recommendation."
    )
    groundwater_context: Optional[GroundwaterResponse] = Field(
        default=None,
        description="The groundwater measurement context used to calculate the recommendation."
    )
    generated_at: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc),
        description="The UTC timestamp when the recommendation response was generated."
    )

    model_config = ConfigDict(from_attributes=True)
