"""
AquaMind AI Explanation Module.

This package houses the Gemini AI Explanation Engine, responsible for converting
RecommendationResponse data into farmer-friendly, structured explanation reports.
Strictly decoupled from business logic and prediction calculations.
"""

from app.ai.gemini_service import gemini_explanation_service, GeminiExplanationService
from app.ai.prompt_builder import prompt_builder, PromptBuilder
from app.ai.response_parser import response_parser, ResponseParser
from app.ai.safety import ai_safety_layer, AISafetyLayer

__all__ = [
    "gemini_explanation_service",
    "GeminiExplanationService",
    "prompt_builder",
    "PromptBuilder",
    "response_parser",
    "ResponseParser",
    "ai_safety_layer",
    "AISafetyLayer",
]
