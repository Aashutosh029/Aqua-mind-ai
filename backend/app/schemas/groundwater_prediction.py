"""
Production Pydantic Schemas for Groundwater Stress Classification.

Module: backend/app/schemas/groundwater_prediction.py
Model:  AquaMind_GW_Model_v1.0
"""

from typing import Dict, Optional
from pydantic import BaseModel, Field

from app.schemas.groundwater_recommendation import GroundwaterRecommendationSchema
from app.schemas.groundwater_explanation import GroundwaterExplanationSchema
from app.schemas.groundwater_action_plan import GroundwaterActionPlanSchema


class GroundwaterPredictionRequest(BaseModel):
    """Production Groundwater Stress Prediction Request Schema.

    Accepts physical coordinates, observation datetime, and current groundwater depth.
    Historical telemetry lag/rolling features are automatically retrieved from the
    backend database via HistoricalTelemetryService and are optional.
    """

    # Required core physical fields
    latitude: float = Field(
        ...,
        ge=-90.0,
        le=90.0,
        description="WGS84 decimal latitude coordinate",
        examples=[27.20],
    )
    longitude: float = Field(
        ...,
        ge=-180.0,
        le=180.0,
        description="WGS84 decimal longitude coordinate",
        examples=[73.74],
    )
    rl_msl: float = Field(
        ...,
        description="Reduced Level above Mean Sea Level (meters)",
        examples=[350.0],
    )

    # Recommended location & time fields
    district: Optional[str] = Field(
        default="Nagaur",
        description="Target district name in Rajasthan",
        examples=["Nagaur"],
    )
    datetime: Optional[str] = Field(
        default=None,
        description="Observation date/time in DD-MM-YYYY HH:MM or ISO format",
        examples=["15-07-2024 12:00"],
    )
    current_depth: Optional[float] = Field(
        default=0.0,
        ge=0.0,
        description="Current groundwater level depth in meters below ground level (m bgl)",
        examples=[25.5],
    )

    # Optional historical context (telemetry lags & rolling stats) — auto-retrieved if omitted
    lag_6h: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Groundwater level 6 hours prior (Optional, automatically resolved from database if omitted)",
        examples=[25.4],
    )
    lag_24h: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Groundwater level 24 hours prior (Optional, automatically resolved from database if omitted)",
        examples=[25.3],
    )
    lag_7d: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Groundwater level 7 days prior (Optional, automatically resolved from database if omitted)",
        examples=[24.8],
    )
    lag_30d: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Groundwater level 30 days prior (Optional, automatically resolved from database if omitted)",
        examples=[23.0],
    )
    rolling_7d_mean: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="7-day backward moving average water depth (Optional, automatically resolved from database if omitted)",
        examples=[25.1],
    )
    rolling_30d_mean: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="30-day backward moving average water depth (Optional, automatically resolved from database if omitted)",
        examples=[24.5],
    )
    rolling_30d_std: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="30-day backward moving standard deviation (Optional, automatically resolved from database if omitted)",
        examples=[0.8],
    )
    allow_fallback_estimates: Optional[bool] = Field(
        default=False,
        description="If True, allows fallback estimation when historical telemetry is missing. Default False (strict mode).",
        examples=[False],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "latitude": 27.20,
                "longitude": 73.74,
                "rl_msl": 350.0,
                "district": "Nagaur",
                "datetime": "15-07-2024 12:00",
                "current_depth": 25.5,
                "allow_fallback_estimates": False,
            }
        }
    }


class ModelInfoSchema(BaseModel):
    """Sub-schema for model details in prediction response."""

    name: str = Field(..., description="Model designation", examples=["AquaMind_GW_Model_v1.0"])
    version: str = Field(..., description="Model version", examples=["v1.0"])


class GroundwaterPredictionResponse(BaseModel):
    """Production Groundwater Stress Prediction Response Schema."""

    prediction: str = Field(
        ...,
        description="Predicted stress level (Safe, Semi-Critical, Critical, Over-Exploited)",
        examples=["Safe"],
    )
    class_id: int = Field(
        ...,
        description="Numeric class ID corresponding to stress label (0: Safe, 1: Semi-Critical, 2: Critical, 3: Over-Exploited)",
        examples=[0],
    )
    confidence: float = Field(
        ...,
        description="Confidence score (highest class probability between 0.0 and 1.0)",
        examples=[0.8103],
    )
    probabilities: Dict[str, float] = Field(
        ...,
        description="Probability distribution across all 4 groundwater stress classes",
        examples=[
            {
                "Safe": 0.8103,
                "Semi-Critical": 0.1772,
                "Critical": 0.0,
                "Over-Exploited": 0.0125,
            }
        ],
    )
    telemetry_source: Optional[str] = Field(
        default="database",
        description="Source of historical telemetry features ('client', 'database', or 'fallback')",
        examples=["database"],
    )
    telemetry_quality: Optional[str] = Field(
        default="FULL",
        description="Quality grade of historical telemetry ('FULL', 'SUFFICIENT', 'DEGRADED', or 'INSUFFICIENT')",
        examples=["FULL"],
    )
    fallback_used: Optional[bool] = Field(
        default=False,
        description="Whether fallback estimation was activated",
        examples=[False],
    )
    model_name: str = Field(
        default="AquaMind_GW_Model_v1.0",
        description="Name of the production model",
        examples=["AquaMind_GW_Model_v1.0"],
    )
    model_version: str = Field(
        default="v1.0",
        description="Production model version string",
        examples=["v1.0"],
    )
    prediction_timestamp: str = Field(
        ...,
        description="ISO 8601 UTC timestamp when prediction was generated",
        examples=["2026-08-04T14:00:00+00:00"],
    )
    prediction_duration_ms: Optional[float] = Field(
        default=None,
        description="Inference execution duration in milliseconds",
        examples=[12.5],
    )
    model: ModelInfoSchema = Field(
        ...,
        description="Detailed model information",
    )
    recommendation: Optional[GroundwaterRecommendationSchema] = Field(
        default=None,
        description="Structured groundwater recommendations based on predicted stress class",
    )
    explanation: Optional[GroundwaterExplanationSchema] = Field(
        default=None,
        description="Explainable AI (XAI) feature importances, current values, and deterministic summary",
    )
    action_plan: Optional[GroundwaterActionPlanSchema] = Field(
        default=None,
        description="Prioritized implementation action plan featuring urgency, expected impact, and time horizons",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "prediction": "Safe",
                "class_id": 0,
                "confidence": 0.8103,
                "probabilities": {
                    "Safe": 0.8103,
                    "Semi-Critical": 0.1772,
                    "Critical": 0.0,
                    "Over-Exploited": 0.0125,
                },
                "telemetry_source": "database",
                "telemetry_quality": "FULL",
                "fallback_used": False,
                "model_name": "AquaMind_GW_Model_v1.0",
                "model_version": "v1.0",
                "prediction_timestamp": "2026-08-04T14:00:00+00:00",
                "prediction_duration_ms": 12.5,
                "model": {
                    "name": "AquaMind_GW_Model_v1.0",
                    "version": "v1.0",
                },
                "recommendation": {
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
                },
                "explanation": {
                    "confidence_score": 0.8103,
                    "confidence_level": "Moderate",
                    "top_features": [
                        {
                            "feature": "lag_24h",
                            "display_name": "Groundwater level during the last day",
                            "value": 25.3,
                            "importance": 22.19
                        }
                    ],
                    "explanation_summary": "Groundwater stress was classified as Safe because recent groundwater measurements and monthly groundwater trends indicate stable conditions. The prediction confidence is Moderate."
                },
                "action_plan": {
                    "overall_priority": "LOW",
                    "actions": [
                        {
                            "priority": 1,
                            "title": "Maintain Sustainable Withdrawal Limits",
                            "description": "Ensure groundwater extraction remains within seasonal natural recharge rates.",
                            "urgency": "Low",
                            "expected_impact": "High",
                            "timeframe": "Long Term"
                        }
                    ],
                    "implementation_summary": "Routine monitoring and sustainable extraction management recommended to preserve safe groundwater levels."
                }
            }
        }
    }


class GroundwaterModelStatusResponse(BaseModel):
    """Health/Status Response Schema for Production Groundwater Stress Model."""

    loaded: bool = Field(..., description="Whether model artifacts are loaded in memory", examples=[True])
    ready: bool = Field(..., description="Whether model is validated and ready for predictions", examples=[True])
    model_name: str = Field(..., description="Production model designation", examples=["AquaMind_GW_Model_v1.0"])
    model_version: str = Field(..., description="Model version", examples=["v1.0"])
    feature_count: int = Field(..., description="Number of features expected by model", examples=[28])
    algorithm: Optional[str] = Field(default="random_forest", description="ML algorithm", examples=["random_forest"])
    artifact_directory: Optional[str] = Field(default=None, description="Directory path of artifacts")
    validation_passed: Optional[bool] = Field(default=True, description="Whether artifact validation passed")

    model_config = {
        "json_schema_extra": {
            "example": {
                "loaded": True,
                "ready": True,
                "model_name": "AquaMind_GW_Model_v1.0",
                "model_version": "v1.0",
                "feature_count": 28,
                "algorithm": "random_forest",
                "artifact_directory": "backend/app/ml/models",
                "validation_passed": True,
            }
        }
    }
