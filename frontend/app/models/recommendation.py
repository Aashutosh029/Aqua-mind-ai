"""
Crop Recommendation Schemas for AquaMind AI Frontend.
Represents parameters for ML model inputs and recommendation responses.
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Any


class CropRecommendationRequest(BaseModel):
    """Parameters representing soil and climate factors submitted to the ML model."""
    nitrogen: float = Field(..., description="Soil Nitrogen content (ratio)", ge=0.0)
    phosphorus: float = Field(..., description="Soil Phosphorus content (ratio)", ge=0.0)
    potassium: float = Field(..., description="Soil Potassium content (ratio)", ge=0.0)
    temperature: float = Field(..., description="Climate temperature (celsius)")
    humidity: float = Field(..., description="Climate relative humidity (percentage)", ge=0.0, le=100.0)
    ph: float = Field(..., description="Soil pH value", ge=0.0, le=14.0)
    rainfall: float = Field(..., description="Climate precipitation/rainfall volume (mm)", ge=0.0)


class RecommendedCrop(BaseModel):
    """Single suggested crop option details."""
    crop_name: str = Field(..., description="Name of the recommended crop")
    confidence: float = Field(..., description="Model prediction probability (ratio)", ge=0.0, le=1.0)
    water_requirements: str = Field(..., description="Recommended irrigation guidelines summary")


class CropRecommendationResponse(BaseModel):
    """Aggregate response containing predicted suggested crops and explanations."""
    recommendations: List[RecommendedCrop] = Field(..., description="Ordered list of recommended crops")
    soil_analysis_summary: str = Field(..., description="Explaining comments regarding current parameters")
