"""
Groundwater Action Plan Schemas (Phase 13.5).

Module: backend/app/schemas/groundwater_action_plan.py

Defines Pydantic models for returning structured, prioritized implementation actions
with urgency ratings, expected impacts, timeframes, and executive implementation summaries.
"""

from typing import List
from pydantic import BaseModel, Field


class GroundwaterActionSchema(BaseModel):
    """Schema representing an individual prioritized action item."""

    priority: int = Field(
        ...,
        description="Priority ranking order (1 = Highest Priority)",
        examples=[1]
    )
    title: str = Field(
        ...,
        description="Action title",
        examples=["Reduce Groundwater Extraction"]
    )
    description: str = Field(
        ...,
        description="Detailed action implementation description",
        examples=["Limit groundwater pumping to essential irrigation only."]
    )
    urgency: str = Field(
        ...,
        description="Implementation urgency tier (Immediate, High, Medium, Low)",
        examples=["Immediate"]
    )
    expected_impact: str = Field(
        ...,
        description="Expected water conservation or replenishment impact (High, Medium, Low)",
        examples=["High"]
    )
    timeframe: str = Field(
        ...,
        description="Recommended implementation time horizon",
        examples=["Next 30 days"]
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "priority": 1,
                "title": "Reduce Groundwater Extraction",
                "description": "Limit groundwater pumping to essential irrigation only.",
                "urgency": "Immediate",
                "expected_impact": "High",
                "timeframe": "Next 30 days"
            }
        }
    }


class GroundwaterActionPlanSchema(BaseModel):
    """Structured Prioritized Action Plan payload for groundwater stress management."""

    overall_priority: str = Field(
        ...,
        description="Overall priority level (LOW, MODERATE, HIGH, VERY_HIGH)",
        examples=["HIGH"]
    )
    actions: List[GroundwaterActionSchema] = Field(
        ...,
        description="Ordered list of prioritized action items",
        min_length=1
    )
    implementation_summary: str = Field(
        ...,
        description="Executive summary of the prioritized action plan",
        examples=["Immediate groundwater conservation measures are recommended to reduce stress on the aquifer."]
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "overall_priority": "HIGH",
                "actions": [
                    {
                        "priority": 1,
                        "title": "Reduce Groundwater Extraction",
                        "description": "Limit groundwater pumping to essential irrigation only.",
                        "urgency": "Immediate",
                        "expected_impact": "High",
                        "timeframe": "Next 30 days"
                    }
                ],
                "implementation_summary": "Immediate groundwater conservation measures are recommended to reduce stress on the aquifer."
            }
        }
    }
