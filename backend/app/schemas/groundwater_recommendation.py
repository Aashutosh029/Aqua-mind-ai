"""
Structured Recommendation Schemas for Groundwater Stress Classification.

Module: backend/app/schemas/groundwater_recommendation.py
"""

from typing import List
from pydantic import BaseModel, Field


class GroundwaterRecommendationSchema(BaseModel):
    """Structured Groundwater Recommendation Schema.

    Provides deterministic, actionable recommendations for groundwater usage,
    irrigation practices, crop planning guidance, water conservation, risk level,
    and advisory summary based on groundwater stress classification.
    """

    risk_level: str = Field(
        ...,
        description="User-facing risk level (LOW, MODERATE, HIGH, VERY_HIGH)",
        examples=["LOW"],
    )
    groundwater: List[str] = Field(
        ...,
        description="Groundwater extraction and monitoring usage guidelines",
        examples=[
            "Maintain current sustainable extraction rates.",
            "Conduct quarterly water level observations across monitoring wells."
        ],
    )
    irrigation: List[str] = Field(
        ...,
        description="Recommended irrigation practices and scheduling efficiency guidelines",
        examples=[
            "Utilize surface or furrow irrigation efficiently without over-allocating.",
            "Adopt drip or micro-sprinkler systems for high-value crops to optimize water distribution."
        ],
    )
    crop: List[str] = Field(
        ...,
        description="Crop planning guidance tailored to groundwater availability",
        examples=[
            "Suitable for standard Kharif and Rabi cropping patterns.",
            "Maintain crop diversification including pulses, oilseeds, and cereals."
        ],
    )
    conservation: List[str] = Field(
        ...,
        description="Water conservation and soil moisture preservation measures",
        examples=[
            "Implement rainwater harvesting structures to support aquifer recharge.",
            "Apply organic mulching to retain soil moisture during peak evaporative demand."
        ],
    )
    summary: str = Field(
        ...,
        description="Executive advisory summary of groundwater status and recommendations",
        examples=[
            "Groundwater levels are within safe operating limits. Maintain current sustainable practices and monitor seasonal fluctuations."
        ],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "risk_level": "LOW",
                "groundwater": [
                    "Maintain current sustainable extraction rates.",
                    "Conduct quarterly water level observations across monitoring wells."
                ],
                "irrigation": [
                    "Utilize surface or furrow irrigation efficiently without over-allocating.",
                    "Adopt drip or micro-sprinkler systems for high-value crops to optimize water distribution."
                ],
                "crop": [
                    "Suitable for standard Kharif and Rabi cropping patterns.",
                    "Maintain crop diversification including pulses, oilseeds, and cereals."
                ],
                "conservation": [
                    "Implement rainwater harvesting structures to support aquifer recharge.",
                    "Apply organic mulching to retain soil moisture during peak evaporative demand."
                ],
                "summary": "Groundwater levels are within safe operating limits. Maintain current sustainable practices and monitor seasonal fluctuations."
            }
        }
    }
