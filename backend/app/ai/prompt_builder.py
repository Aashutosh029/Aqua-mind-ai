"""
Prompt Builder Module.

Constructs structured, injection-safe prompts from RecommendationResponse objects
for consumption by Gemini AI.
"""

from app.schemas.recommendation import RecommendationResponse
from app.ai.safety import ai_safety_layer

class PromptBuilder:
    """
    Service responsible for converting RecommendationResponse data models into single,
    well-formatted prompts for Gemini explanation generation.
    """

    def build_explanation_prompt(self, recommendation: RecommendationResponse) -> str:
        """
        Builds a comprehensive prompt summarizing the existing RecommendationResponse object.
        """
        district_name = recommendation.district.district_name if recommendation.district else "District"
        state = recommendation.district.state if recommendation.district else "Rajasthan"
        
        # Weather Context
        w = recommendation.weather_context
        weather_str = (
            f"Temperature: {w.temperature:.1f}°C, Humidity: {w.humidity:.0f}%, Rainfall: {w.rainfall:.1f} mm, "
            f"Condition: {w.weather_main or 'Clear'} ({w.weather_description or 'normal'})"
            if w else "Live weather unavailable; standard regional climate metrics applied."
        )

        # Groundwater Context
        gw = recommendation.groundwater_context
        gw_status = recommendation.water_management.groundwater_status
        gw_str = (
            f"Water Table Depth: {abs(gw.water_level):.1f} m bgl, Status Category: {gw_status}, "
            f"Data Source: {gw.source}"
            if gw else f"Groundwater Category: {gw_status}"
        )

        # Crop Recommendations List
        crop_lines = []
        for idx, rec in enumerate(recommendation.recommendations, 1):
            details_str = ""
            if rec.crop_details:
                details_str = f" [Season: {rec.crop_details.season}, Water Demand: {rec.crop_details.water_requirement:.1f} mm]"
            reasons_str = "; ".join(rec.reasons) if rec.reasons else "Aligned with soil and environmental parameters."
            crop_lines.append(
                f"  {idx}. {rec.crop_name.title()} (Suitability Score: {rec.suitability_score * 100:.1f}%){details_str}\n"
                f"     Justification Factors: {reasons_str}"
            )
        crops_text = "\n".join(crop_lines) if crop_lines else "No specific crop recommendations returned."

        # Water Management
        wm = recommendation.water_management
        wm_text = (
            f"Groundwater Status: {wm.groundwater_status}\n"
            f"Irrigation Required: {'Yes' if wm.irrigation_required else 'No'}\n"
            f"Irrigation Strategy: {wm.irrigation_strategy}\n"
            f"Predicted Water Deficit: {wm.predicted_water_deficit:.1f} mm"
        )

        # Alerts
        alert_lines = [f"- [{a.severity}] {a.alert_type}: {a.message}" for a in recommendation.alerts]
        alerts_text = "\n".join(alert_lines) if alert_lines else "No critical environmental warnings reported."

        prompt = f"""
=== AQUAMIND AI RECOMMENDATION RESPONSE PAYLOAD ===

1. TARGET DISTRICT & LOCATION:
   District: {ai_safety_layer.sanitize_prompt_text(district_name)}, State: {state}

2. AMBIENT WEATHER TELEMETRY:
   {weather_str}

3. GROUNDWATER & AQUIFER TELEMETRY:
   {gw_str}

4. ML MODEL CROP RECOMMENDATIONS (RANKED BY SUITABILITY):
{crops_text}

5. WATER RESOURCE MANAGEMENT ADVISORY:
   {wm_text}

6. ACTIVE ENVIRONMENTAL ALERTS & WARNINGS:
   {alerts_text}

=== EXPLANATION GENERATION INSTRUCTIONS ===
- Explain the data provided above in simple, encouraging, farmer-friendly language.
- DO NOT predict new crops or recommend crops not listed above.
- DO NOT change the ranking or suitability scores.
- Explain WHY the top crop fits the local weather and groundwater status.
- Highlight water-saving techniques (e.g. drip irrigation, mulching) based on the water deficit.
- Ensure all 10 required schema fields (summary, weather_analysis, groundwater_analysis, recommended_crop_explanation, crop_comparison, water_management_summary, environmental_risks, farmer_guidance, best_practices, long_term_advice) are thoroughly populated.
"""
        return prompt.strip()


prompt_builder = PromptBuilder()
