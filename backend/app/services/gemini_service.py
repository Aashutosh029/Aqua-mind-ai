import json
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import Optional
from app.core.config import settings
from app.core.logger import logger
from app.core.prompts import AI_REPORT_SYSTEM_PROMPT

class AIReportSchema(BaseModel):
    executive_summary: str = Field(description="A brief high-level summary of the district's overall situation.")
    weather_analysis: str = Field(description="Detailed analysis of the current weather metrics.")
    groundwater_analysis: str = Field(description="Detailed analysis of the groundwater depth, status, and trend.")
    agricultural_assessment: str = Field(description="Overall assessment of farming conditions based on water and weather.")
    crop_recommendation_review: str = Field(description="Review of the suggested crop, if available.")
    risk_assessment: str = Field(description="Identification of potential risks (e.g., drought, heavy rain, extreme heat).")
    water_conservation_suggestions: str = Field(description="Actionable advice on preserving groundwater.")
    action_plan: str = Field(description="A bulleted list or clear set of immediate actions for farmers.")
    overall_conclusion: str = Field(description="Final concluding remarks.")

class GeminiService:
    def __init__(self):
        # The new google-genai SDK uses genai.Client
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        # Default to gemini-2.5-flash for fast, structured generation
        self.model_name = "gemini-2.5-flash"

    async def generate_structured_report(self, user_prompt: str) -> dict:
        """
        Calls Gemini using the strict JSON schema.
        We run this synchronously in a thread or via async wrappers if available, 
        but google-genai supports asyncio directly with aio.
        """
        try:
            logger.info("Invoking Gemini for AI Report generation...")
            
            # Use structured output feature of gemini-2.5-flash
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=AI_REPORT_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=AIReportSchema,
                    temperature=0.2, # Low temperature for analytical consistency
                ),
            )
            
            # The response text should be a valid JSON string matching the schema
            raw_text = response.text
            parsed_json = json.loads(raw_text)
            return parsed_json
            
        except Exception as e:
            logger.error(f"Gemini API generation failed: {e}")
            raise Exception("Failed to generate AI report using Gemini.") from e

gemini_service = GeminiService()
