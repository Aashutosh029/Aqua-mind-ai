from fastapi import APIRouter, status
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/ponds", tags=["Ponds"])

@router.get("/", response_model=MessageResponse, status_code=status.HTTP_200_OK, summary="Get ponds placeholder")
async def get_ponds():
    """Placeholder endpoint for ponds check."""
    return {"message": "Coming Soon"}
