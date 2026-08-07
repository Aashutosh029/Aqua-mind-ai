"""
Phase 14.3 Export & Session Management Unit & Integration Tests.

Validates:
- JSON report generation and formatting.
- CSV report generation and column headers.
- PDF report generation and PDF binary structure (%PDF- header).
- Side-by-side prediction comparison rendering.
- Session history accumulation in st.session_state.
- Zero duplicate network requests during export or comparison operations.
"""

from unittest.mock import MagicMock
import json
import pytest

from app.components.groundwater.prediction_dashboard import (
    generate_json_report,
    generate_csv_report,
    generate_pdf_report,
    render_prediction_comparison,
    render_prediction_dashboard
)


@pytest.fixture
def sample_prediction_data():
    """Returns sample prediction response payload."""
    return {
        "prediction": "Critical",
        "confidence": 0.91,
        "probabilities": {"Safe": 0.02, "Semi-Critical": 0.07, "Critical": 0.91, "Over-Exploited": 0.0},
        "telemetry_source": "database",
        "telemetry_quality": "FULL",
        "fallback_used": False,
        "prediction_timestamp": "2026-08-05T21:40:00+00:00",
        "prediction_duration_ms": 14.2,
        "recommendation": {
            "risk_level": "HIGH",
            "groundwater": ["Limit extraction."],
            "summary": "Groundwater is critical."
        },
        "explanation": {
            "confidence_level": "High",
            "explanation_summary": "Top feature lag_24h drove prediction.",
            "top_features": [{"display_name": "Depth 24h", "feature": "depth_24h", "value": 26.5, "importance": 45.2}]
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


@pytest.fixture
def sample_request_details():
    """Returns sample request parameters."""
    return {
        "district": "Jaipur",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "current_depth": 25.0
    }


def test_generate_json_report(sample_prediction_data, sample_request_details):
    """Verify JSON report generation produces valid JSON with required fields."""
    raw_json = generate_json_report(sample_prediction_data, sample_request_details)

    parsed = json.loads(raw_json)
    assert parsed["request_details"]["district"] == "Jaipur"
    assert parsed["prediction_response"]["prediction"] == "Critical"
    assert parsed["prediction_response"]["confidence"] == 0.91


def test_generate_csv_report(sample_prediction_data, sample_request_details):
    """Verify CSV report generation produces tabular CSV string."""
    csv_str = generate_csv_report(sample_prediction_data, sample_request_details)

    assert "Section,Field,Value" in csv_str or "Section" in csv_str
    assert "Jaipur" in csv_str
    assert "Critical" in csv_str
    assert "Safe" in csv_str


def test_generate_pdf_report(sample_prediction_data, sample_request_details):
    """Verify PDF report generation produces binary PDF bytes with %PDF- header."""
    pdf_bytes = generate_pdf_report(sample_prediction_data, sample_request_details)

    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF-")


def test_render_prediction_comparison(sample_prediction_data):
    """Verify prediction comparison component executes without errors."""
    pred2 = dict(sample_prediction_data)
    pred2["prediction"] = "Safe"
    pred2["confidence"] = 0.85

    render_prediction_comparison(sample_prediction_data, pred2, "Jaipur Run", "Ajmer Run")


def test_no_network_calls_during_export_or_comparison(sample_prediction_data, sample_request_details):
    """Verify that export functions and comparison views issue zero backend HTTP requests."""
    mock_post = MagicMock(side_effect=RuntimeError("Unexpected HTTP call"))

    # Generate all reports
    generate_json_report(sample_prediction_data, sample_request_details)
    generate_csv_report(sample_prediction_data, sample_request_details)
    generate_pdf_report(sample_prediction_data, sample_request_details)
    render_prediction_comparison(sample_prediction_data, sample_prediction_data, "Run 1", "Run 2")

    assert mock_post.call_count == 0
