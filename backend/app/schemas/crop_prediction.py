"""
Crop Prediction Schema Module.

Defines the Pydantic schemas for the Crop Prediction API endpoints,
handling request validation and response serialization.
"""

from pydantic import BaseModel, Field


class CropPredictionRequest(BaseModel):
    """
    Schema representing the input features required for recommending a crop.
    """

    n: float = Field(
        ...,
        ge=0.0,
        description="Nitrogen content ratio in the soil (mg/kg)",
        examples=[90.0]
    )
    p: float = Field(
        ...,
        ge=0.0,
        description="Phosphorus content ratio in the soil (mg/kg)",
        examples=[42.0]
    )
    k: float = Field(
        ...,
        ge=0.0,
        description="Potassium content ratio in the soil (mg/kg)",
        examples=[43.0]
    )
    temperature: float = Field(
        ...,
        description="Ambient temperature in Celsius",
        examples=[20.88]
    )
    humidity: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Relative humidity percentage (0 to 100%)",
        examples=[82.0]
    )
    ph: float = Field(
        ...,
        ge=0.0,
        le=14.0,
        description="pH value of the soil (0.0 to 14.0)",
        examples=[6.5]
    )
    rainfall: float = Field(
        ...,
        ge=0.0,
        description="Average rainfall in millimeters (mm)",
        examples=[202.94]
    )


class CropPredictionResponse(BaseModel):
    """
    Schema representing the predicted recommended crop and the model's confidence level.
    """

    prediction: str = Field(
        ...,
        description="The recommended crop name based on input soil and weather conditions",
        examples=["rice"]
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="The confidence score of the crop prediction (0.0 to 1.0)",
        examples=[0.85]
    )
