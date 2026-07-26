from fastapi import APIRouter, status
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/diagnosis", tags=["Diagnosis"])

@router.get("/", response_model=MessageResponse, status_code=status.HTTP_200_OK, summary="Get diagnosis placeholder")
async def get_diagnosis():
    """Placeholder endpoint for crop diagnosis check."""
    return {"message": "Coming Soon"}
