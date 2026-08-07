"""
Unit & Integration Tests for Prioritized Action Plan Engine (Phase 13.5).

Validates action priority ordering, urgency ratings, expected impacts, timeframes,
deterministic implementation summaries, schema serialization, prediction pipeline integration,
and backward compatibility.
"""

import pytest

from app.schemas.groundwater_action_plan import (
    GroundwaterActionSchema,
    GroundwaterActionPlanSchema,
)
from app.schemas.groundwater_prediction import GroundwaterPredictionResponse
from app.services.action_plan_service import (
    ActionPlanService,
    action_plan_service,
)
from app.ml.prediction_service import get_prediction_service
from app.ml.groundwater_stress_loader import get_loader as get_gw_stress_loader

# Ensure groundwater_stress_loader is ready for testing
gw_loader = get_gw_stress_loader()
if not gw_loader.is_ready:
    gw_loader.load()

STRESS_CLASSES = ["Safe", "Semi-Critical", "Critical", "Over-Exploited"]
EXPECTED_OVERALL_PRIORITY = {
    "Safe": "LOW",
    "Semi-Critical": "MODERATE",
    "Critical": "HIGH",
    "Over-Exploited": "VERY_HIGH",
}


def test_action_plan_generation_all_stress_levels():
    """
    Test that ActionPlanService generates valid prioritized action plans across all 4 stress classes.
    """
    service = ActionPlanService()

    for stress in STRESS_CLASSES:
        plan = service.generate_action_plan(stress)

        assert isinstance(plan, GroundwaterActionPlanSchema)
        assert plan.overall_priority == EXPECTED_OVERALL_PRIORITY[stress]
        assert len(plan.actions) >= 1
        assert len(plan.implementation_summary) > 20

        # Verify priority ordering is strictly ascending
        priorities = [a.priority for a in plan.actions]
        assert priorities == sorted(priorities)
        assert priorities[0] == 1


def test_action_item_schema_fields_and_enums():
    """
    Test that individual action items contain valid urgency, expected impact, and timeframes.
    """
    plan = action_plan_service.generate_action_plan("Critical")

    valid_urgency = {"Immediate", "High", "Medium", "Low"}
    valid_impact = {"High", "Medium", "Low"}

    for act in plan.actions:
        assert isinstance(act, GroundwaterActionSchema)
        assert act.priority >= 1
        assert len(act.title) > 3
        assert len(act.description) > 10
        assert act.urgency in valid_urgency
        assert act.expected_impact in valid_impact
        assert len(act.timeframe) >= 3


def test_deterministic_summary_generation():
    """
    Test that implementation summaries are 100% deterministic based on stress level and top action.
    """
    plan1 = action_plan_service.generate_action_plan("Over-Exploited")
    plan2 = action_plan_service.generate_action_plan("Over-Exploited")

    assert plan1.model_dump() == plan2.model_dump()
    assert plan1.implementation_summary == plan2.implementation_summary
    assert "Immediate groundwater conservation" in plan1.implementation_summary


def test_schema_deserialization_and_backward_compatibility():
    """
    Test that GroundwaterPredictionResponse schema parses payloads with or without action_plan.
    """
    base_payload = {
        "prediction": "Critical",
        "class_id": 2,
        "confidence": 0.92,
        "probabilities": {"Safe": 0.01, "Semi-Critical": 0.07, "Critical": 0.92, "Over-Exploited": 0.0},
        "telemetry_source": "database",
        "telemetry_quality": "FULL",
        "fallback_used": False,
        "prediction_timestamp": "2026-08-05T11:30:00+00:00",
        "prediction_duration_ms": 11.2,
        "model": {"name": "AquaMind_GW_Model_v1.0", "version": "v1.0"},
    }

    # Test backward compatibility: payload without action_plan
    resp1 = GroundwaterPredictionResponse.model_validate(base_payload)
    assert resp1.action_plan is None

    # Test payload with action_plan
    payload_with_plan = dict(base_payload)
    payload_with_plan["action_plan"] = {
        "overall_priority": "HIGH",
        "actions": [
            {
                "priority": 1,
                "title": "Enforce Strict Extraction Moratoriums",
                "description": "Prohibit new deep borewell drilling.",
                "urgency": "Immediate",
                "expected_impact": "High",
                "timeframe": "Next 30 days",
            }
        ],
        "implementation_summary": "Immediate groundwater conservation measures are recommended to reduce stress on the aquifer.",
    }

    resp2 = GroundwaterPredictionResponse.model_validate(payload_with_plan)
    assert resp2.action_plan is not None
    assert resp2.action_plan.overall_priority == "HIGH"
    assert resp2.action_plan.actions[0].priority == 1
    assert resp2.action_plan.actions[0].urgency == "Immediate"


def test_prediction_service_integration_returns_action_plan():
    """
    Test that GroundwaterPredictionService returns action_plan in prediction dictionary.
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
    assert "action_plan" in result

    plan_data = result["action_plan"]
    assert "overall_priority" in plan_data
    assert "actions" in plan_data
    assert "implementation_summary" in plan_data
    assert len(plan_data["actions"]) >= 1
    assert plan_data["actions"][0]["priority"] == 1
