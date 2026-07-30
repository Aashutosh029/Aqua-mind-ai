from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database.session import get_db
from app.schemas.groundwater import (
    GroundwaterCreate, GroundwaterUpdate, GroundwaterResponse, 
    GroundwaterAnalyticsResponse, GroundwaterTrendResponse,
    StatewideOverviewResponse, DistrictSummaryResponse,
    SeasonalRechargeResponse, MLReadinessResponse, StatewideInsightsResponse
)
from app.services import groundwater_service

from app.schemas.groundwater_prediction import GroundwaterPredictionRequest, GroundwaterPredictionResponse
from app.services.groundwater_prediction_service import groundwater_prediction_service

router = APIRouter(prefix="/groundwater", tags=["Groundwater"])

@router.post("/predict", response_model=GroundwaterPredictionResponse, status_code=status.HTTP_200_OK, summary="Predict groundwater level depth")
async def predict_groundwater(request: GroundwaterPredictionRequest, db: AsyncSession = Depends(get_db)):
    """Predict groundwater level depth (meters bgl) for a location/district."""
    return await groundwater_prediction_service.predict(request=request, db=db)

@router.post("/", response_model=GroundwaterResponse, status_code=status.HTTP_201_CREATED, summary="Create a new groundwater record")
async def create_groundwater(groundwater_in: GroundwaterCreate, db: AsyncSession = Depends(get_db)):
    """Create a new groundwater data record."""
    return await groundwater_service.create_groundwater_record(db=db, obj_in=groundwater_in)

@router.get("/", response_model=List[GroundwaterResponse], status_code=status.HTTP_200_OK, summary="Get all groundwater records")
async def get_all_groundwater(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Retrieve all groundwater records."""
    return await groundwater_service.get_all(db=db, skip=skip, limit=limit)

@router.get("/overview", response_model=StatewideOverviewResponse, status_code=status.HTTP_200_OK, summary="Get statewide groundwater overview")
async def get_statewide_overview(db: AsyncSession = Depends(get_db)):
    """Return Rajasthan level groundwater summary."""
    return await groundwater_service.get_statewide_overview(db=db)

@router.get("/insights", response_model=StatewideInsightsResponse, status_code=status.HTTP_200_OK, summary="Get statewide analytical insights")
async def get_statewide_insights(db: AsyncSession = Depends(get_db)):
    """Return statewide analytical insights derived from the validated dataset."""
    return await groundwater_service.get_statewide_insights(db=db)

@router.get("/{groundwater_id}", response_model=GroundwaterResponse, status_code=status.HTTP_200_OK, summary="Get a groundwater record by ID")
async def get_groundwater(groundwater_id: int, db: AsyncSession = Depends(get_db)):
    """Retrieve a specific groundwater record by its ID."""
    return await groundwater_service.get_groundwater(db=db, record_id=groundwater_id)

@router.get("/district/{district_id}", response_model=List[GroundwaterResponse], status_code=status.HTTP_200_OK, summary="Get groundwater records by district")
async def get_groundwater_by_district(district_id: int, skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Retrieve groundwater records belonging to a specific district."""
    return await groundwater_service.get_groundwater_by_district(db=db, district_id=district_id, skip=skip, limit=limit)

@router.get("/district/{district_id}/summary", response_model=DistrictSummaryResponse, status_code=status.HTTP_200_OK, summary="Get complete district analytics summary")
async def get_district_summary(district_id: int, db: AsyncSession = Depends(get_db)):
    """Return complete district analytics summary."""
    return await groundwater_service.get_district_summary(db=db, district_id=district_id)

@router.get("/district/{district_id}/analytics", response_model=GroundwaterAnalyticsResponse, status_code=status.HTTP_200_OK, summary="Get groundwater analytics by district")
async def get_groundwater_analytics(district_id: int, db: AsyncSession = Depends(get_db)):
    """Retrieve processed groundwater analytics for a specific district."""
    analytics = await groundwater_service.get_analytics_for_district(db=db, district_id=district_id)
    if not analytics:
        raise HTTPException(status_code=404, detail="No groundwater data found for district")
    return analytics

@router.get("/district/{district_id}/trends", response_model=List[GroundwaterTrendResponse], status_code=status.HTTP_200_OK, summary="Get groundwater trends by district")
async def get_groundwater_trends(district_id: int, limit: int = 6, db: AsyncSession = Depends(get_db)):
    """Retrieve historical groundwater trends for a specific district."""
    return await groundwater_service.get_trends_for_district(db=db, district_id=district_id, limit=limit)

@router.get("/district/{district_id}/history", response_model=List[GroundwaterTrendResponse], status_code=status.HTTP_200_OK, summary="Get yearly groundwater history")
async def get_groundwater_history(district_id: int, db: AsyncSession = Depends(get_db)):
    """Return yearly groundwater trend."""
    return await groundwater_service.get_trends_for_district(db=db, district_id=district_id, limit=100)

@router.get("/district/{district_id}/seasonal", response_model=SeasonalRechargeResponse, status_code=status.HTTP_200_OK, summary="Get seasonal recharge analytics")
async def get_seasonal_recharge(district_id: int, db: AsyncSession = Depends(get_db)):
    """Return seasonal recharge analytics."""
    return await groundwater_service.get_seasonal_recharge(db=db, district_id=district_id)

@router.get("/district/{district_id}/readiness", response_model=MLReadinessResponse, status_code=status.HTTP_200_OK, summary="Get ML readiness metrics")
async def get_ml_readiness(district_id: int, db: AsyncSession = Depends(get_db)):
    """Return ML readiness metrics."""
    return await groundwater_service.get_ml_readiness(db=db, district_id=district_id)

@router.put("/{groundwater_id}", response_model=GroundwaterResponse, status_code=status.HTTP_200_OK, summary="Update a groundwater record")
async def update_groundwater(groundwater_id: int, groundwater_in: GroundwaterUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing groundwater record's details."""
    return await groundwater_service.update_groundwater(db=db, record_id=groundwater_id, obj_in=groundwater_in)

@router.delete("/{groundwater_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a groundwater record")
async def delete_groundwater(groundwater_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a groundwater record by its ID."""
    await groundwater_service.delete_groundwater(db=db, record_id=groundwater_id)
