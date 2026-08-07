"""
Groundwater Prediction Explanation Schemas (Phase 13.3).

Module: backend/app/schemas/groundwater_explanation.py

Defines Pydantic models for returning Explainable AI (XAI) feature importances,
current feature values, qualitative confidence levels, and deterministic explanation summaries.
"""

from typing import List
from pydantic import BaseModel, Field


class FeatureImportanceSchema(BaseModel):
    """Schema representing an individual feature's importance, current value, and human-readable label."""

    feature: str = Field(
        ...,
        description="Technical feature name in the prediction feature vector",
        examples=["lag_24h"]
    )
    display_name: str = Field(
        ...,
        description="Human-readable description of the feature",
        examples=["Groundwater level during the last day"]
    )
    value: float = Field(
        ...,
        description="Current feature value used during inference",
        examples=[-35.2]
    )
    importance: float = Field(
        ...,
        description="Feature importance percentage in model prediction (0.0 to 100.0%)",
        examples=[22.19]
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "feature": "lag_24h",
                "display_name": "Groundwater level during the last day",
                "value": -35.2,
                "importance": 22.19
            }
        }
    }


class GroundwaterExplanationSchema(BaseModel):
    """Structured Explainable AI (XAI) explanation payload for a groundwater stress prediction."""

    confidence_score: float = Field(
        ...,
        description="Quantitative model prediction confidence score (0.0 to 1.0)",
        examples=[0.9125]
    )
    confidence_level: str = Field(
        ...,
        description="Qualitative confidence rating (Very High, High, Moderate, Low)",
        examples=["High"]
    )
    top_features: List[FeatureImportanceSchema] = Field(
        ...,
        description="Top contributing features ranked by Random Forest model importance",
        min_length=1
    )
    explanation_summary: str = Field(
        ...,
        description="Deterministic executive explanation summarizing key predictive drivers",
        examples=["Groundwater stress was classified as Critical because recent groundwater measurements and monthly groundwater trends indicate persistent depletion. The prediction confidence is High."]
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "confidence_score": 0.9125,
                "confidence_level": "High",
                "top_features": [
                    {
                        "feature": "lag_24h",
                        "display_name": "Groundwater level during the last day",
                        "value": -35.2,
                        "importance": 22.19
                    },
                    {
                        "feature": "rolling_30d_mean",
                        "display_name": "Average groundwater level over the past month",
                        "value": -33.8,
                        "importance": 18.45
                    }
                ],
                "explanation_summary": "Groundwater stress was classified as Critical because recent groundwater measurements and monthly groundwater trends indicate persistent depletion. The prediction confidence is High."
            }
        }
    }
