from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.schemas.common import MessageResponse
from app.services.recommendation_service import recommendation_service, RecommendationServiceError
from app.core.logger import logger

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])

@router.get(
    "/",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Get recommendation status placeholder"
)
async def get_recommendations():
    """Placeholder endpoint for recommendations status check."""
    return {"message": "Coming Soon"}

@router.post(
    "",
    response_model=RecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate agricultural and water recommendations",
    description="Generates tailored crop suitability recommendations, water management advice, and environmental hazard alerts for a target district."
)
async def generate_recommendations(
    request: RecommendationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate dynamic recommendations for a district using environmental data and ML predictions.
    """
    logger.info(f"Received recommendation request for district ID: {request.district_id}")
    try:
        return await recommendation_service.generate_recommendations(db, request)
    except RecommendationServiceError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
    except Exception as exc:
        logger.exception(f"Unhandled error in recommendation generation: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal error occurred while generating recommendations."
        )
