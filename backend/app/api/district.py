from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database.session import get_db
from app.schemas.district import DistrictCreate, DistrictUpdate, DistrictResponse
from app.services import district_service

router = APIRouter(prefix="/districts", tags=["Districts"])

@router.post("/", response_model=DistrictResponse, status_code=status.HTTP_201_CREATED, summary="Create a new district")
async def create_district(district_in: DistrictCreate, db: AsyncSession = Depends(get_db)):
    """Create a new district record."""
    return await district_service.create_district(db=db, obj_in=district_in)

@router.get("/", response_model=List[DistrictResponse], status_code=status.HTTP_200_OK, summary="Get all districts")
async def get_all_districts(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Retrieve all district records."""
    return await district_service.get_all_districts(db=db, skip=skip, limit=limit)

@router.get("/{district_id}", response_model=DistrictResponse, status_code=status.HTTP_200_OK, summary="Get a district by ID")
async def get_district(district_id: int, db: AsyncSession = Depends(get_db)):
    """Retrieve a specific district by its ID."""
    return await district_service.get_district(db=db, district_id=district_id)

@router.put("/{district_id}", response_model=DistrictResponse, status_code=status.HTTP_200_OK, summary="Update a district")
async def update_district(district_id: int, district_in: DistrictUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing district's details."""
    return await district_service.update_district(db=db, district_id=district_id, obj_in=district_in)

@router.delete("/{district_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a district")
async def delete_district(district_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a district by its ID."""
    await district_service.delete_district(db=db, district_id=district_id)
