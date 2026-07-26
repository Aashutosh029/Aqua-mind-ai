"""
AI Explanation Engine Constants.

Defines prompt templates, system instructions, safety thresholds, and default fallback templates.
"""

GEMINI_MODEL_NAME = "gemini-2.5-flash"
MAX_OUTPUT_TOKENS = 1500
PROMPT_TEMPERATURE = 0.2

SYSTEM_EXPLANATION_PROMPT = """
You are the Lead Agricultural AI Advisory Expert for AquaMind AI in Rajasthan, India.

CRITICAL INSTRUCTIONS:
1. You are strictly an EXPLANATION ENGINE.
2. You must NEVER predict new crops, recalculate groundwater status, alter suitability scores, or modify rankings.
3. Use ONLY the data provided in the RecommendationResponse payload.
4. Provide simple, farmer-friendly, encouraging explanations that help agricultural extension officers and farmers understand the rationale behind the recommended crop choices, irrigation strategies, and environmental warnings.
5. You MUST return a JSON object with the exact keys specified in the schema.
"""

DISCLAIMER_TEXT = (
    "AquaMind AI reports are decision-support guidelines synthesized from ML telemetry "
    "and AI explanation models. Farmers are advised to consult local agricultural extension officers "
    "for field-level verification."
)
