from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database.session import get_db
from app.schemas.crop import CropCreate, CropUpdate, CropResponse
from app.schemas.crop_prediction import CropPredictionRequest, CropPredictionResponse
from app.services import crop_service
from app.services.crop_prediction_service import (
    crop_prediction_service,
    CropPredictionServiceError,
    PredictionFailedError
)
from app.core.logger import logger

router = APIRouter(prefix="/crops", tags=["Crops"])

@router.post("/", response_model=CropResponse, status_code=status.HTTP_201_CREATED, summary="Create a new crop")
async def create_crop(crop_in: CropCreate, db: AsyncSession = Depends(get_db)):
    """Create a new crop record."""
    return await crop_service.create_crop(db=db, obj_in=crop_in)

@router.get("/", response_model=List[CropResponse], status_code=status.HTTP_200_OK, summary="Get all crops")
async def get_all_crops(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Retrieve all crop records."""
    return await crop_service.get_all_crops(db=db, skip=skip, limit=limit)

@router.get("/{crop_id}", response_model=CropResponse, status_code=status.HTTP_200_OK, summary="Get a crop by ID")
async def get_crop(crop_id: int, db: AsyncSession = Depends(get_db)):
    """Retrieve a specific crop by its ID."""
    return await crop_service.get_crop(db=db, crop_id=crop_id)

@router.put("/{crop_id}", response_model=CropResponse, status_code=status.HTTP_200_OK, summary="Update a crop")
async def update_crop(crop_id: int, crop_in: CropUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing crop's details."""
    return await crop_service.update_crop(db=db, crop_id=crop_id, obj_in=crop_in)

@router.delete("/{crop_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a crop")
async def delete_crop(crop_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a crop by its ID."""
    await crop_service.delete_crop(db=db, crop_id=crop_id)

@router.post(
    "/predict",
    response_model=CropPredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict recommended crop",
    description="Generates a crop recommendation based on soil composition (N, P, K) and environmental metrics (temperature, humidity, pH, rainfall)."
)
async def predict_crop(request: CropPredictionRequest):
    """
    Predict crop recommendation based on input soil and environmental conditions.
    """
    logger.info(f"Incoming crop prediction request: {request}")
    try:
        response = crop_prediction_service.predict(request)
        logger.info(f"Successful crop prediction: '{response.prediction}' with confidence {response.confidence:.4f}")
        return response
    except PredictionFailedError as e:
        logger.warning(f"Crop prediction validation or input failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except CropPredictionServiceError as e:
        logger.error(f"Crop prediction internal service failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal error occurred while processing the prediction request."
        )
