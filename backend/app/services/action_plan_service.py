"""
Prioritized Action Plan Service Module (Phase 13.5).

Module: backend/app/services/action_plan_service.py

Reads action definitions from the Groundwater Knowledge Base and converts stress prediction
results into structured, prioritized implementation action plans with urgency ratings,
expected impact levels, timeframes, and executive implementation summaries.

Zero external dependencies (No DB, FastAPI, or ML model dependencies).
"""

import logging
from typing import Any, Dict, List, Optional

from app.schemas.groundwater_action_plan import (
    GroundwaterActionSchema,
    GroundwaterActionPlanSchema,
)
from app.services.recommendation_loader import get_recommendation_loader

logger = logging.getLogger("aquamind.services.action_plan_service")


class ActionPlanService:
    """Service for generating Prioritized Action Plans for groundwater management."""

    def generate_action_plan(
        self,
        predicted_label: str
    ) -> GroundwaterActionPlanSchema:
        """Generate structured prioritized action plan for a predicted groundwater stress level.

        Parameters
        ----------
        predicted_label : str
            Predicted groundwater stress label (Safe, Semi-Critical, Critical, Over-Exploited).

        Returns
        -------
        GroundwaterActionPlanSchema
            Structured action plan payload containing overall_priority, sorted actions, and summary.
        """
        loader = get_recommendation_loader()
        rec_data = loader.get_recommendation_for_stress(predicted_label)

        overall_priority = str(rec_data.get("risk_level", "LOW")).strip()
        raw_actions = rec_data.get("actions", [])

        actions_list: List[GroundwaterActionSchema] = []

        for idx, act in enumerate(raw_actions, start=1):
            if isinstance(act, dict):
                actions_list.append(
                    GroundwaterActionSchema(
                        priority=int(act.get("priority", idx)),
                        title=str(act.get("title", f"Action {idx}")),
                        description=str(act.get("description", "")),
                        urgency=str(act.get("urgency", "Medium")),
                        expected_impact=str(act.get("expected_impact", "Medium")),
                        timeframe=str(act.get("timeframe", "Next 30 days")),
                    )
                )

        # Sort actions strictly by priority ascending
        actions_list.sort(key=lambda a: a.priority)

        # Default fallback action if knowledge file has no explicit actions array
        if not actions_list:
            actions_list.append(
                GroundwaterActionSchema(
                    priority=1,
                    title="Monitor Groundwater Extraction",
                    description="Conduct regular water level monitoring and regulate extraction.",
                    urgency="Medium",
                    expected_impact="Medium",
                    timeframe="Next 30 days",
                )
            )

        top_title = actions_list[0].title
        label_str = str(predicted_label).strip()

        if label_str in ("Critical", "Over-Exploited"):
            summary_str = f"Immediate groundwater conservation measures are recommended to reduce stress on the aquifer. Key focus: {top_title}."
        elif label_str == "Semi-Critical":
            summary_str = f"Targeted water demand management and micro-irrigation adoption recommended. Key focus: {top_title}."
        else:
            summary_str = f"Routine monitoring and sustainable extraction management recommended to preserve safe groundwater levels. Key focus: {top_title}."

        return GroundwaterActionPlanSchema(
            overall_priority=overall_priority,
            actions=actions_list,
            implementation_summary=summary_str,
        )


# Global singleton instance
action_plan_service = ActionPlanService()
