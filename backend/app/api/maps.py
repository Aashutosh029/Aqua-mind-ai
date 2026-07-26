from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from app.database.session import get_db
from app.schemas.maps import MapSummaryResponse
from app.services.maps_service import maps_service
from app.core.geojson_loader import geojson_loader

router = APIRouter(prefix="/maps", tags=["Maps"])

@router.get("/summary", response_model=MapSummaryResponse, status_code=status.HTTP_200_OK, summary="Get aggregated map summary")
async def get_map_summary(db: AsyncSession = Depends(get_db)):
    """
    Retrieve an aggregated summary of all districts, including their latest weather and groundwater telemetry.
    """
    return await maps_service.get_map_summary(db=db)

@router.get("/geojson", status_code=status.HTTP_200_OK, summary="Get Rajasthan District GeoJSON")
async def get_map_geojson():
    """
    Retrieve the cached GeoJSON polygons for rendering the map boundaries.
    """
    data = geojson_loader.load_geojson()
    if not data:
        raise HTTPException(status_code=500, detail="GeoJSON data unavailable")
    return data
