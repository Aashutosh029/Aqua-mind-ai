"""
Pydantic Schemas for Groundwater Level Prediction.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class GroundwaterPredictionRequest(BaseModel):
    """
    Simplified client payload schema for Groundwater Level Prediction.
    Accepts natural real-world parameters only.
    """
    district: str = Field(
        ...,
        description="Target district name in Rajasthan (e.g. Nagaur, Bikaner, Ajmer, Jaipur)",
        examples=["Nagaur"]
    )
    station: Optional[str] = Field(
        default=None,
        description="Monitoring station ID (e.g. RJGW_0025)",
        examples=["RJGW_0025"]
    )
    district_lgd_code: Optional[int] = Field(
        default=None,
        description="Official LGD integer code for the district",
        examples=[107]
    )
    tehsil: Optional[str] = Field(
        default=None,
        description="Tehsil name",
        examples=["NAGAUR"]
    )
    block: Optional[str] = Field(
        default=None,
        description="Block name",
        examples=["NAGAUR"]
    )
    village: Optional[str] = Field(
        default=None,
        description="Village name",
        examples=["Nagaur"]
    )
    latitude: Optional[float] = Field(
        default=None,
        description="GPS Decimal Latitude coordinate",
        examples=[27.2]
    )
    longitude: Optional[float] = Field(
        default=None,
        description="GPS Decimal Longitude coordinate",
        examples=[73.7]
    )
    rl_msl: Optional[float] = Field(
        default=None,
        description="Reduced level relative to mean sea level (meters)",
        examples=[300.0]
    )
    data_acquisition_time: Optional[str] = Field(
        default=None,
        description="Observation date/time in DD-MM-YYYY HH:MM or ISO format",
        examples=["01-05-2020 08:00"]
    )


class GroundwaterPredictionResponse(BaseModel):
    """
    Standard Response Schema for Groundwater Level Prediction.
    """
    status: str = Field(..., description="API execution status", examples=["success"])
    predicted_groundwater_level: float = Field(
        ...,
        description="Predicted water level depth in meters below ground level (m bgl)",
        examples=[70.7097]
    )
    unit: str = Field(default="meters bgl", description="Unit of measurement")
    district: str = Field(..., description="Target district", examples=["Nagaur"])
    station: Optional[str] = Field(default=None, description="Monitoring station", examples=["RJGW_0025"])
    model_name: str = Field(default="AquaMind_Groundwater_GB_v1", description="Model version")
    prediction_timestamp: str = Field(..., description="Timestamp of prediction")
    input_received: Dict[str, Optional[str]] = Field(..., description="Summary of input fields")
    message: str = Field(default="Groundwater prediction generated successfully", description="Status message")
