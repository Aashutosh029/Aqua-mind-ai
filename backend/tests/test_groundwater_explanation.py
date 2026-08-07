"""
Unit & Integration Tests for Explainable AI (XAI) Foundation (Phase 13.3).

Validates feature importance extraction, current feature value extraction, display name mapping,
qualitative confidence tiers, deterministic summary generation, schema validation, and prediction API integration.
"""

from unittest.mock import MagicMock
import numpy as np
import pandas as pd
import pytest

from app.schemas.groundwater_explanation import (
    FeatureImportanceSchema,
    GroundwaterExplanationSchema,
)
from app.schemas.groundwater_prediction import GroundwaterPredictionResponse
from app.services.explanation_service import (
    ExplanationService,
    explanation_service,
    FEATURE_DISPLAY_NAMES,
)
from app.ml.prediction_service import get_prediction_service
from app.ml.groundwater_stress_loader import get_loader as get_gw_stress_loader

gw_loader = get_gw_stress_loader()
if not gw_loader.is_ready:
    gw_loader.load()


class DummyRFModel:
    """Mock Random Forest model with feature_importances_ and feature_names_in_."""

    def __init__(self):
        self.feature_names_in_ = np.array([
            "lag_6h", "lag_24h", "lag_7d", "lag_30d",
            "rolling_7d_mean", "rolling_30d_mean", "rolling_30d_std",
            "drawdown_rate_30d", "monsoon_recovery_idx", "hydro_zone"
        ])
        # Total importance sums to 1.0
        self.feature_importances_ = np.array([
            0.05, 0.25, 0.10, 0.15,
            0.12, 0.18, 0.08,
            0.04, 0.02, 0.01
        ])


def test_confidence_qualitative_interpretation():
    """
    Test qualitative confidence tier categorization logic across all threshold ranges.
    """
    service = ExplanationService()
    assert service.get_qualitative_confidence(0.98) == "Very High"
    assert service.get_qualitative_confidence(0.95) == "Very High"
    assert service.get_qualitative_confidence(0.92) == "High"
    assert service.get_qualitative_confidence(0.90) == "High"
    assert service.get_qualitative_confidence(0.85) == "Moderate"
    assert service.get_qualitative_confidence(0.75) == "Moderate"
    assert service.get_qualitative_confidence(0.60) == "Low"
    assert service.get_qualitative_confidence(0.0) == "Low"


def test_feature_display_name_mapping():
    """
    Test translation of technical feature names into human-readable descriptions.
    """
    service = ExplanationService()
    assert service.get_feature_display_name("lag_24h") == "Historical observation depth (24h lag)"
    assert service.get_feature_display_name("rolling_30d_mean") == "30-day historical moving average"
    # Test fallback formatting for unlisted feature
    assert service.get_feature_display_name("custom_sensor_val") == "Custom Sensor Val"


def test_top_k_feature_importance_extraction_and_ordering():
    """
    Test top 5 feature extraction, percentage calculations, value matching, and descending importance order.
    """
    model = DummyRFModel()
    feature_df = pd.DataFrame([{
        "lag_6h": -20.0,
        "lag_24h": -35.2,
        "lag_7d": -30.0,
        "lag_30d": -28.0,
        "rolling_7d_mean": -26.0,
        "rolling_30d_mean": -33.8,
        "rolling_30d_std": 1.5,
        "drawdown_rate_30d": 0.5,
        "monsoon_recovery_idx": 0.2,
        "hydro_zone": 1.0,
    }])

    exp = explanation_service.explain_prediction(
        model=model,
        feature_dataframe=feature_df,
        predicted_label="Critical",
        confidence=0.9125,
        top_k=5
    )

    assert isinstance(exp, GroundwaterExplanationSchema)
    assert exp.confidence_score == 0.9125
    assert exp.confidence_level == "High"
    assert len(exp.top_features) == 5

    # Verify descending importance ordering
    importances = [f.importance for f in exp.top_features]
    assert importances == sorted(importances, reverse=True)

    # Top 1 feature should be lag_24h (0.25 -> 25.0%)
    top_1 = exp.top_features[0]
    assert top_1.feature == "lag_24h"
    assert top_1.display_name == "Historical observation depth (24h lag)"
    assert top_1.value == -35.2
    assert top_1.importance == 25.0

    # Top 2 feature should be rolling_30d_mean (0.18 -> 18.0%)
    top_2 = exp.top_features[1]
    assert top_2.feature == "rolling_30d_mean"
    assert top_2.value == -33.8
    assert top_2.importance == 18.0


def test_deterministic_explanation_summary():
    """
    Test that explanation summaries are 100% deterministic based on stress label and confidence tier.
    """
    service = ExplanationService()
    s1 = service.generate_explanation_summary("Critical", "High")
    s2 = service.generate_explanation_summary("Critical", "High")

    assert s1 == s2
    assert "Critical" in s1
    assert "High" in s1
    assert "persistent depletion" in s1

    s_safe = service.generate_explanation_summary("Safe", "Very High")
    assert "Safe" in s_safe
    assert "stable conditions" in s_safe
    assert "Very High" in s_safe


def test_schema_deserialization_and_backward_compatibility():
    """
    Test that GroundwaterPredictionResponse schema parses payloads with or without explanation.
    """
    base_payload = {
        "prediction": "Safe",
        "class_id": 0,
        "confidence": 0.85,
        "probabilities": {"Safe": 0.85, "Semi-Critical": 0.15},
        "telemetry_source": "database",
        "telemetry_quality": "FULL",
        "fallback_used": False,
        "prediction_timestamp": "2026-08-05T11:00:00+00:00",
        "prediction_duration_ms": 10.0,
        "model": {"name": "AquaMind_GW_Model_v1.0", "version": "v1.0"},
    }

    # Backward compatibility: parsing without explanation
    resp1 = GroundwaterPredictionResponse.model_validate(base_payload)
    assert resp1.explanation is None

    # Parsing with explanation object
    payload_with_exp = dict(base_payload)
    payload_with_exp["explanation"] = {
        "confidence_score": 0.85,
        "confidence_level": "Moderate",
        "top_features": [
            {
                "feature": "lag_24h",
                "display_name": "Groundwater level during the last day",
                "value": -10.5,
                "importance": 30.0,
            }
        ],
        "explanation_summary": "Groundwater stress was classified as Safe because recent groundwater measurements indicate stable conditions. The prediction confidence is Moderate.",
    }

    resp2 = GroundwaterPredictionResponse.model_validate(payload_with_exp)
    assert resp2.explanation is not None
    assert resp2.explanation.confidence_level == "Moderate"
    assert resp2.explanation.top_features[0].feature == "lag_24h"


def test_prediction_service_integration_returns_explanation():
    """
    Test that GroundwaterPredictionService returns explanation in prediction dictionary.
    """
    req = {
        "latitude": 27.20,
        "longitude": 73.74,
        "rl_msl": 350.0,
        "district": "Nagaur",
        "current_depth": 25.5,
        "allow_fallback_estimates": True
    }

    service = get_prediction_service()
    result = service.predict(req, allow_fallback_estimates=True)

    assert "prediction" in result
    assert "explanation" in result

    exp_data = result["explanation"]
    assert "confidence_score" in exp_data
    assert "confidence_level" in exp_data
    assert "top_features" in exp_data
    assert "explanation_summary" in exp_data
    assert len(exp_data["top_features"]) == 5
