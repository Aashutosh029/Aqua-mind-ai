from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database.session import get_db
from app.schemas.weather import WeatherCreate, WeatherUpdate, WeatherResponse
from app.services import weather_service, district_service

router = APIRouter(prefix="/weather", tags=["Weather"])

@router.post("/", response_model=WeatherResponse, status_code=status.HTTP_201_CREATED, summary="Create a new weather record")
async def create_weather(weather_in: WeatherCreate, db: AsyncSession = Depends(get_db)):
    """Create a new weather data record."""
    return await weather_service.create_weather_record(db=db, obj_in=weather_in)

@router.get("/", response_model=List[WeatherResponse], status_code=status.HTTP_200_OK, summary="Get all weather records")
async def get_all_weather(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Retrieve all weather records."""
    return await weather_service.get_all(db=db, skip=skip, limit=limit)

@router.get("/{weather_id}", response_model=WeatherResponse, status_code=status.HTTP_200_OK, summary="Get a weather record by ID")
async def get_weather(weather_id: int, db: AsyncSession = Depends(get_db)):
    """Retrieve a specific weather record by its ID."""
    return await weather_service.get_weather(db=db, weather_id=weather_id)

@router.get("/district/{district_id}", response_model=List[WeatherResponse], status_code=status.HTTP_200_OK, summary="Get weather records by district")
async def get_weather_by_district(district_id: int, skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Retrieve weather records belonging to a specific district."""
    return await weather_service.get_weather_by_district(db=db, district_id=district_id, skip=skip, limit=limit)

@router.put("/{weather_id}", response_model=WeatherResponse, status_code=status.HTTP_200_OK, summary="Update a weather record")
async def update_weather(weather_id: int, weather_in: WeatherUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing weather record's details."""
    return await weather_service.update_weather(db=db, weather_id=weather_id, obj_in=weather_in)

@router.delete("/{weather_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a weather record")
async def delete_weather(weather_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a weather record by its ID."""
    await weather_service.delete_weather(db=db, weather_id=weather_id)

@router.get("/live/{district_id}", response_model=WeatherResponse, status_code=status.HTTP_200_OK, summary="Get or sync today's live weather for a district")
async def get_live_weather_for_district(district_id: int, db: AsyncSession = Depends(get_db)):
    """
    Retrieve live weather for the specified district. If today's data is already 
    saved in database, it returns it; otherwise, it pulls it from OpenWeather.
    """
    district = await district_service.get_district(db=db, district_id=district_id)
    return await weather_service.sync_weather_for_district(db=db, district=district)
