from fastapi import APIRouter, status
from app.schemas.common import HealthResponse

router = APIRouter(tags=["Health Check"])

@router.get("/health", response_model=HealthResponse, status_code=status.HTTP_200_OK, summary="Get service health status")
async def check_health():
    """Retrieve service health status, application name, and API version."""
    return {
        "status": "healthy",
        "application": "AquaMind AI",
        "version": "1.0.0"
    }
