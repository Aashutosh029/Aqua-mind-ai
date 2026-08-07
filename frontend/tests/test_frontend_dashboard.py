"""
Frontend AI Dashboard Integration Tests (Phase 14.1).

Validates GroundwaterService.predict_groundwater_stress API client calls, error handling,
and render_prediction_dashboard component execution.
"""

from unittest.mock import MagicMock
import pytest

from app.services.groundwater_service import GroundwaterService
from app.components.groundwater.prediction_dashboard import render_prediction_dashboard
from app.utils.errors import APIClientError


class MockAPIClient:
    """Mock API Client for testing GroundwaterService."""

    def __init__(self, should_fail=False, status_code=200, return_data=None):
        self.should_fail = should_fail
        self.status_code = status_code
        self.return_data = return_data or {}

    def post(self, endpoint, json_data=None, token=None):
        if self.should_fail:
            raise APIClientError("Mock API error", status_code=self.status_code)
        mock_res = MagicMock()
        mock_res.is_success = (200 <= self.status_code < 300)
        mock_res.status_code = self.status_code
        mock_res.data = self.return_data
        return mock_res


def test_predict_groundwater_stress_success():
    """
    Test that predict_groundwater_stress sends POST request to groundwater/predict and returns backend response.
    """
    mock_payload = {
        "prediction": "Critical",
        "confidence": 0.91,
        "probabilities": {"Safe": 0.02, "Semi-Critical": 0.07, "Critical": 0.91, "Over-Exploited": 0.0},
        "telemetry_source": "database",
        "telemetry_quality": "FULL",
        "fallback_used": False,
        "recommendation": {
            "risk_level": "HIGH",
            "groundwater": ["Limit extraction."],
            "summary": "Groundwater is critical."
        },
        "explanation": {
            "confidence_level": "High",
            "explanation_summary": "Top feature lag_24h drove prediction.",
            "top_features": [{"display_name": "Depth 24h", "value": 26.5, "importance": 45.2}]
        },
        "action_plan": {
            "overall_priority": "HIGH",
            "actions": [
                {
                    "priority": 1,
                    "title": "Moratorium",
                    "description": "Stop borewells.",
                    "urgency": "Immediate",
                    "expected_impact": "High",
                    "timeframe": "Next 30 days"
                }
            ],
            "implementation_summary": "Immediate action required."
        }
    }

    mock_client = MockAPIClient(status_code=200, return_data=mock_payload)
    service = GroundwaterService(mock_client)

    result = service.predict_groundwater_stress({"district": "Nagaur", "current_depth": 25.0})

    assert result == mock_payload
    assert result["prediction"] == "Critical"
    assert result["action_plan"]["overall_priority"] == "HIGH"


def test_predict_groundwater_stress_error_handling():
    """
    Test that predict_groundwater_stress raises APIClientError on server failure.
    """
    mock_client = MockAPIClient(should_fail=True, status_code=503)
    service = GroundwaterService(mock_client)

    with pytest.raises(APIClientError) as exc_info:
        service.predict_groundwater_stress({"district": "Jaisalmer", "current_depth": 45.0})

    assert exc_info.value.status_code == 503


def test_render_prediction_dashboard_executes_without_error():
    """
    Test that render_prediction_dashboard accepts full backend payload without errors.
    """
    full_payload = {
        "prediction": "Safe",
        "confidence": 0.85,
        "probabilities": {"Safe": 0.85, "Semi-Critical": 0.10, "Critical": 0.05, "Over-Exploited": 0.0},
        "telemetry_source": "database",
        "telemetry_quality": "FULL",
        "fallback_used": False,
        "prediction_timestamp": "2026-08-05T11:40:00+00:00",
        "prediction_duration_ms": 14.2,
        "recommendation": {
            "risk_level": "LOW",
            "groundwater": ["Maintain current pumping."],
            "irrigation": ["Adopt drip."],
            "crop": ["Pulses, oilseeds."],
            "conservation": ["Rainwater harvesting."],
            "summary": "Safe limits."
        },
        "explanation": {
            "confidence_level": "High",
            "explanation_summary": "Stable trend.",
            "top_features": [{"display_name": "Depth 24h", "value": 14.2, "importance": 30.0}]
        },
        "action_plan": {
            "overall_priority": "LOW",
            "actions": [
                {
                    "priority": 1,
                    "title": "Sustainable Pumping",
                    "description": "Maintain limits.",
                    "urgency": "Low",
                    "expected_impact": "High",
                    "timeframe": "Long Term"
                }
            ],
            "implementation_summary": "Routine monitoring."
        }
    }

    request_payload = {
        "district": "Jaipur",
        "latitude": 26.91,
        "longitude": 75.78,
        "current_depth": 15.0
    }

    # Verify component function completes execution without throwing exceptions
    render_prediction_dashboard(full_payload, request_payload)


def test_trend_color_mapping():
    """Verify centralized trend color mapping helper returns correct properties."""
    from app.utils.groundwater import get_trend_color_props

    rec = get_trend_color_props("Groundwater Recovering")
    assert rec["badge"] == "success"
    assert rec["color"] == "#10b981"

    dec = get_trend_color_props("Groundwater Declining")
    assert dec["badge"] == "danger"
    assert dec["color"] == "#ef4444"

    stb = get_trend_color_props("Stable")
    assert stb["badge"] == "info"
    assert stb["color"] == "#3b82f6"


def test_groundwater_charts_empty_state():
    """Verify render_groundwater_charts handles empty volumetric telemetry cleanly."""
    from app.components.groundwater.groundwater_charts import render_groundwater_charts

    sample_trends = [
        {"year": 2021, "depth": 15.2},
        {"year": 2022, "depth": 16.1},
        {"year": 2023, "depth": 17.0}
    ]
    # Should execute without throwing exceptions
    render_groundwater_charts(sample_trends)
    render_groundwater_charts([])


def test_render_prediction_dashboard_handles_none_values():
    """Verify render_prediction_dashboard and report generators safely handle None sub-payloads."""
    from app.components.groundwater.prediction_dashboard import (
        render_prediction_dashboard,
        generate_csv_report,
        generate_json_report,
        generate_pdf_report,
    )

    payload_with_nones = {
        "prediction": "Safe",
        "confidence": 0.85,
        "probabilities": None,
        "telemetry_source": None,
        "telemetry_quality": None,
        "fallback_used": False,
        "prediction_timestamp": None,
        "prediction_duration_ms": None,
        "recommendation": None,
        "explanation": None,
        "action_plan": None
    }

    req = {"district": "Jaipur", "latitude": 26.91, "longitude": 75.78, "current_depth": 15.0}

    # Should execute without throwing AttributeError or Exception
    csv_res = generate_csv_report(payload_with_nones, req)
    json_res = generate_json_report(payload_with_nones, req)
    pdf_res = generate_pdf_report(payload_with_nones, req)

    assert "Confidence Level" in csv_res
    assert isinstance(json_res, str)
    assert isinstance(pdf_res, bytes)

    render_prediction_dashboard(payload_with_nones, req)


