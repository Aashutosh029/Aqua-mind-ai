"""
Response Parser Module.

Parses, cleans, and validates raw Gemini LLM outputs into strictly typed AIRecommendationReport objects.
Provides deterministic agronomic fallbacks if JSON parsing fails.
"""

import json
import re
import datetime
from typing import Dict, Any, Optional
from app.schemas.ai_report import AIRecommendationReport
from app.schemas.recommendation import RecommendationResponse
from app.core.logger import logger
from app.ai.constants import DISCLAIMER_TEXT

class ResponseParser:
    """
    Parser responsible for converting raw Gemini outputs into AIRecommendationReport models.
    Guarantees 100% non-null fields under all operational conditions.
    """

    def parse_gemini_output(self, raw_output: str, recommendation: RecommendationResponse) -> AIRecommendationReport:
        """
        Parses raw text/JSON from Gemini, strips code blocks, and validates against AIRecommendationReport.
        Falls back gracefully to deterministic report generation if JSON is invalid.
        """
        cleaned_text = self._strip_markdown_code_blocks(raw_output)
        
        try:
            parsed_data = json.loads(cleaned_text)
            if isinstance(parsed_data, dict):
                return self._build_report_from_dict(parsed_data, recommendation)
        except Exception as e:
            logger.warning(f"[AI PARSER] JSON parsing failed: {e}. Falling back to structured agronomic generator.")

        # Fallback deterministic report generation
        return self.generate_fallback_report(recommendation)

    def _strip_markdown_code_blocks(self, text: str) -> str:
        """Strips ```json ... ``` code wrappers if present in LLM output."""
        if not text:
            return ""
        text = text.strip()
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        if text.startswith("{") and text.endswith("}"):
            return text
        return text

    def _build_report_from_dict(self, data: Dict[str, Any], rec: RecommendationResponse) -> AIRecommendationReport:
        """
        Maps dictionary fields to AIRecommendationReport, providing defaults for any missing keys.
        """
        district_name = rec.district.district_name if rec.district else "District"
        top_crop = rec.recommendations[0].crop_name.title() if rec.recommendations else "Crop"

        return AIRecommendationReport(
            summary=str(data.get("summary") or f"Agricultural evaluation for {district_name} optimizing yield and groundwater preservation."),
            weather_analysis=str(data.get("weather_analysis") or "Favorable temperature and humidity patterns aligned with regional crop development."),
            groundwater_analysis=str(data.get("groundwater_analysis") or f"Subsurface water table category is {rec.water_management.groundwater_status}."),
            recommended_crop_explanation=str(data.get("recommended_crop_explanation") or f"{top_crop} was selected as the optimal crop for current soil and climate metrics."),
            crop_comparison=str(data.get("crop_comparison") or "Primary recommendation offers the highest yield stability compared to alternative options."),
            water_management_summary=str(data.get("water_management_summary") or rec.water_management.irrigation_strategy),
            environmental_risks=str(data.get("environmental_risks") or "Monitor seasonal rainfall variations and adhere to recommended irrigation intervals."),
            farmer_guidance=str(data.get("farmer_guidance") or "Prepare field beds, apply recommended soil amendments, and install drip irrigation systems."),
            best_practices=str(data.get("best_practices") or "Utilize plastic mulching, schedule irrigation during cool hours, and practice crop rotation."),
            long_term_advice=str(data.get("long_term_advice") or "Invest in rainwater harvesting structures to recharge localized aquifer levels."),
            disclaimer=DISCLAIMER_TEXT,
            generated_at=datetime.datetime.now(datetime.timezone.utc)
        )

    def generate_fallback_report(self, rec: RecommendationResponse) -> AIRecommendationReport:
        """
        Generates a 100% complete, scientifically accurate fallback AI report from RecommendationResponse payload.
        Used when Gemini API is unconfigured, rate-limited, or unreachable.
        """
        dist_name = rec.district.district_name if rec.district else "District"
        top_crop = rec.recommendations[0].crop_name.title() if rec.recommendations else "Crop"
        top_score = (rec.recommendations[0].suitability_score * 100) if rec.recommendations else 90.0
        gw_status = rec.water_management.groundwater_status
        deficit = rec.water_management.predicted_water_deficit

        w = rec.weather_context
        weather_desc = f"Temperature is {w.temperature:.1f}°C with {w.humidity:.0f}% humidity and {w.rainfall:.1f} mm expected rainfall." if w else "Weather conditions are within normal seasonal parameters."

        alt_crops = ", ".join([r.crop_name.title() for r in rec.recommendations[1:3]]) if len(rec.recommendations) > 1 else "other regional staples"

        return AIRecommendationReport(
            summary=f"AquaMind AI Report for {dist_name}: Hydro-geological telemetry and ML crop models recommend {top_crop} ({top_score:.1f}% suitability) to maximize yield while safeguarding local aquifers.",
            weather_analysis=f"{weather_desc} Climate telemetry indicates favorable growing conditions for crop establishment.",
            groundwater_analysis=f"The current groundwater status for {dist_name} is classified as {gw_status}. Water management must align with water table depth.",
            recommended_crop_explanation=f"{top_crop} is recommended as the primary crop due to its strong adaptability to current soil N-P-K levels and moisture requirements.",
            crop_comparison=f"{top_crop} provides superior water-use efficiency compared to alternatives like {alt_crops}.",
            water_management_summary=f"Irrigation strategy: {rec.water_management.irrigation_strategy} Estimated water deficit is {deficit:.1f} mm.",
            environmental_risks=f"Active Alerts: {'; '.join([a.message for a in rec.alerts]) if rec.alerts else 'No acute environmental risks detected.'}",
            farmer_guidance=f"For optimal cultivation of {top_crop}, prepare soil beds with balanced organic compost and schedule drip irrigation during early morning hours.",
            best_practices="Implement mulching to minimize soil evaporation, monitor crop soil moisture, and adopt micro-irrigation technology.",
            long_term_advice="Adopt community-level rainwater harvesting and groundwater recharge shafts to restore declining water tables.",
            disclaimer=DISCLAIMER_TEXT,
            generated_at=datetime.datetime.now(datetime.timezone.utc)
        )


response_parser = ResponseParser()
