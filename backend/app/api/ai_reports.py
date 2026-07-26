"""
AI Reports API Router Module.

Exposes endpoints for generating AI-powered explanation reports from RecommendationResponse payloads.
Strictly decoupled from business logic and prediction models.
"""

from fastapi import APIRouter, Depends, status, HTTPException
from app.schemas.ai_report import AIReportRequest, AIRecommendationReport
from app.schemas.recommendation import RecommendationResponse
from app.ai.gemini_service import gemini_explanation_service
from app.core.logger import logger

router = APIRouter(tags=["AI Explanation Reports"])


@router.post(
    "/ai-report",
    response_model=AIRecommendationReport,
    status_code=status.HTTP_200_OK,
    summary="Generate AI Agricultural Explanation Report",
    description=(
        "Consumes an already generated RecommendationResponse payload and uses Gemini AI "
        "to synthesize a structured, farmer-friendly explanation report. "
        "Does NOT query database or perform ML predictions."
    )
)
async def generate_ai_explanation_report(request: AIReportRequest):
    """
    Generate structured AI explanation report from a RecommendationResponse.
    """
    logger.info("[API] Incoming POST /api/v1/ai-report request.")
    try:
        if not request.recommendation:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="RecommendationResponse payload is required."
            )
        
        report = await gemini_explanation_service.generate_explanation_report(request.recommendation)
        return report

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"[API] Error in AI report generation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate AI explanation report. Please verify input schema."
        )


@router.post(
    "/ai-reports/generate",
    response_model=AIRecommendationReport,
    status_code=status.HTTP_200_OK,
    summary="Generate AI Explanation Report (Alias Endpoint)",
    include_in_schema=True
)
async def generate_ai_report_alias(request: AIReportRequest):
    """Alias route for generating AI explanation reports."""
    return await generate_ai_explanation_report(request)
