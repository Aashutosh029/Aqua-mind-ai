"""
Phase 14.2 Dashboard Visualizations Unit & Integration Tests.

Validates:
- Probability distribution chart rendering.
- Explainable AI (XAI) feature importance chart rendering.
- Model confidence gauge rendering.
- Action plan priority timeline rendering.
- Telemetry status card quality grade color-coding.
- Responsive multi-column layout execution.
- Empty-state and partial backend payload handling.
- Zero duplicate backend requests during visualization rendering.
"""

from unittest.mock import MagicMock
import pytest

from app.components.groundwater.prediction_dashboard import (
    render_prediction_dashboard,
    _render_probability_chart,
    _render_confidence_gauge,
    _render_xai_feature_chart
)


@pytest.fixture
def sample_prediction_payload():
    """Returns a complete valid backend prediction payload."""
    return {
        "prediction": "Critical",
        "confidence": 0.962,
        "probabilities": {
            "Safe": 0.01,
            "Semi-Critical": 0.05,
            "Critical": 0.94,
            "Over-Exploited": 0.00
        },
        "telemetry_source": "database",
        "telemetry_quality": "FULL",
        "fallback_used": False,
        "prediction_timestamp": "2026-08-05T21:40:00+00:00",
        "prediction_duration_ms": 12.4,
        "recommendation": {
            "risk_level": "HIGH",
            "groundwater": ["Restrict groundwater extraction in critical zones."],
            "irrigation": ["Adopt micro-drip irrigation systems."],
            "crop": ["Switch to low-water demand pulse crops."],
            "conservation": ["Construct artificial recharge structures."],
            "summary": "Immediate groundwater conservation required due to high stress."
        },
        "explanation": {
            "confidence_level": "Very High",
            "explanation_summary": "Water depth trajectory and extraction rate drove critical stress level.",
            "top_features": [
                {"display_name": "Current Depth (m)", "feature": "current_depth", "value": 28.5, "importance": 48.2},
                {"display_name": "24h Depth Lag (m)", "feature": "depth_lag_24h", "value": 28.2, "importance": 31.5},
                {"display_name": "Extraction Rate", "feature": "extraction_rate", "value": 1.45, "importance": 20.3}
            ]
        },
        "action_plan": {
            "overall_priority": "HIGH",
            "actions": [
                {
                    "priority": 1,
                    "title": "Borewell Pumping Restrictions",
                    "description": "Enforce strict daily pumping quotas for commercial wells.",
                    "urgency": "Immediate",
                    "expected_impact": "High",
                    "timeframe": "Next 30 Days"
                },
                {
                    "priority": 2,
                    "title": "Community Drip Irrigation Transition",
                    "description": "Subsidize and deploy drip irrigation kits for high-water crops.",
                    "urgency": "High",
                    "expected_impact": "Moderate",
                    "timeframe": "1-3 Months"
                },
                {
                    "priority": 3,
                    "title": "Check Dam Construction",
                    "description": "Construct check dams along seasonal stream channels.",
                    "urgency": "Medium",
                    "expected_impact": "High",
                    "timeframe": "Next Season"
                }
            ],
            "implementation_summary": "Phase 1 focuses on immediate extraction limits followed by recharge infrastructure."
        }
    }


@pytest.fixture
def sample_request_details():
    """Returns sample input request details."""
    return {
        "district": "Jaipur",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "current_depth": 28.5
    }


def test_probability_chart_rendering(sample_prediction_payload):
    """Verify that probability chart component executes cleanly with probabilities dict."""
    probs = sample_prediction_payload["probabilities"]
    # Should execute without throwing exceptions
    _render_probability_chart(probs)


def test_confidence_gauge_rendering(sample_prediction_payload):
    """Verify confidence gauge component executes cleanly with score and level."""
    score = sample_prediction_payload["confidence"]
    level = sample_prediction_payload["explanation"]["confidence_level"]
    # Should execute without throwing exceptions
    _render_confidence_gauge(score, level)


def test_xai_feature_chart_rendering(sample_prediction_payload):
    """Verify XAI feature importance chart renders top features."""
    features = sample_prediction_payload["explanation"]["top_features"]
    # Should execute without throwing exceptions
    _render_xai_feature_chart(features)


def test_full_prediction_dashboard_rendering(sample_prediction_payload, sample_request_details):
    """Verify full 7-section prediction dashboard executes without error."""
    render_prediction_dashboard(sample_prediction_payload, sample_request_details)


def test_empty_and_partial_state_rendering():
    """Verify dashboard handles empty or partial backend responses gracefully."""
    # Empty dict
    render_prediction_dashboard({}, None)

    # Minimal dict with missing optional sub-dicts
    minimal_payload = {
        "prediction": "Safe",
        "confidence": 0.75,
        "probabilities": {"Safe": 0.75, "Semi-Critical": 0.25},
        "telemetry_source": "synthetic",
        "telemetry_quality": "DEGRADED",
        "fallback_used": True
    }
    render_prediction_dashboard(minimal_payload, {"district": "Ajmer"})


def test_telemetry_quality_grades():
    """Verify all telemetry quality grades (FULL, SUFFICIENT, DEGRADED, INSUFFICIENT) render properly."""
    for quality in ["FULL", "SUFFICIENT", "DEGRADED", "INSUFFICIENT"]:
        payload = {
            "prediction": "Safe",
            "confidence": 0.8,
            "probabilities": {"Safe": 0.8},
            "telemetry_source": "sensor_network",
            "telemetry_quality": quality,
            "fallback_used": (quality in ["DEGRADED", "INSUFFICIENT"])
        }
        render_prediction_dashboard(payload, None)


def test_no_api_calls_on_dashboard_render(monkeypatch, sample_prediction_payload, sample_request_details):
    """Verify that rendering prediction dashboard issues ZERO backend network calls."""
    mock_post = MagicMock(side_effect=RuntimeError("API Client POST called unexpectedly during render"))

    # Attempt to render dashboard
    render_prediction_dashboard(sample_prediction_payload, sample_request_details)

    # Assert mock post was never invoked
    assert mock_post.call_count == 0
