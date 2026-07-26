"""
Gemini Explanation Service Module.

Coordinates prompt assembly, safe API invocation of Google Gemini LLM, retry logic,
latency logging, and structured response parsing.
Strictly acts as an EXPLANATION ENGINE for existing RecommendationResponse objects.
"""

import time
import asyncio
from typing import Optional
from google import genai
from google.genai import types

from app.core.config import settings
from app.core.logger import logger
from app.schemas.recommendation import RecommendationResponse
from app.schemas.ai_report import AIRecommendationReport
from app.ai.constants import GEMINI_MODEL_NAME, SYSTEM_EXPLANATION_PROMPT, PROMPT_TEMPERATURE, MAX_OUTPUT_TOKENS
from app.ai.prompt_builder import prompt_builder
from app.ai.response_parser import response_parser


class GeminiExplanationService:
    """
    Service responsible for explaining RecommendationResponse payloads using Gemini AI.
    Never performs crop prediction or scientific groundwater calculations.
    """

    def __init__(self):
        self._client: Optional[genai.Client] = None
        self._init_client()

    def _init_client(self):
        """Initializes the google-genai Client if GEMINI_API_KEY is configured."""
        api_key = getattr(settings, "GEMINI_API_KEY", "") or ""
        if api_key and api_key != "mock_key" and api_key != "your_gemini_api_key_here":
            try:
                self._client = genai.Client(api_key=api_key)
                logger.info("[GEMINI AI] Gemini Client initialized successfully.")
            except Exception as e:
                logger.error(f"[GEMINI AI] Failed to initialize Gemini Client: {e}")
                self._client = None
        else:
            logger.info("[GEMINI AI] GEMINI_API_KEY not configured. Operating in deterministic explanation mode.")
            self._client = None

    async def generate_explanation_report(
        self, recommendation: RecommendationResponse
    ) -> AIRecommendationReport:
        """
        Main entry point for generating AI explanation reports.
        Accepts RecommendationResponse, builds prompt, invokes Gemini with retries, and returns AIRecommendationReport.
        """
        start_time = time.time()
        district_name = recommendation.district.district_name if recommendation.district else "District"
        logger.info(f"[GEMINI AI] Building explanation report prompt for district: {district_name}")

        prompt = prompt_builder.build_explanation_prompt(recommendation)

        if not self._client:
            logger.info("[GEMINI AI] Client unavailable. Returning deterministic agronomic explanation report.")
            return response_parser.generate_fallback_report(recommendation)

        # Attempt Gemini API call with retries
        max_retries = 2
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"[GEMINI AI] Executing Gemini API call (Attempt {attempt}/{max_retries})...")
                
                # Execute async call to Gemini 2.5 Flash
                response = await self._client.aio.models.generate_content(
                    model=GEMINI_MODEL_NAME,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_EXPLANATION_PROMPT,
                        response_mime_type="application/json",
                        response_schema=AIRecommendationReport,
                        temperature=PROMPT_TEMPERATURE,
                        max_output_tokens=MAX_OUTPUT_TOKENS
                    ),
                )

                elapsed_ms = (time.time() - start_time) * 1000
                logger.info(f"[GEMINI AI] Gemini API call succeeded in {elapsed_ms:.1f}ms.")
                
                raw_text = response.text or ""
                return response_parser.parse_gemini_output(raw_text, recommendation)

            except Exception as e:
                logger.warning(f"[GEMINI AI] Attempt {attempt} failed: {e}")
                if attempt < max_retries:
                    await asyncio.sleep(0.5)

        logger.error("[GEMINI AI] All Gemini API attempts failed. Falling back to deterministic report generator.")
        return response_parser.generate_fallback_report(recommendation)


gemini_explanation_service = GeminiExplanationService()
# Singleton alias
GeminiExplanationService_instance = gemini_explanation_service
