from fastapi import APIRouter, status
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/sensors", tags=["Sensors"])

@router.get("/", response_model=MessageResponse, status_code=status.HTTP_200_OK, summary="Get sensors placeholder")
async def get_sensors():
    """Placeholder endpoint for sensors check."""
    return {"message": "Coming Soon"}
