from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, asc
from typing import Optional, List

from app.models.groundwater import Groundwater
from app.schemas.groundwater import GroundwaterCreate, GroundwaterUpdate
from app.repositories.base_repository import BaseRepository

class GroundwaterRepository(BaseRepository[Groundwater, GroundwaterCreate, GroundwaterUpdate]):
    async def get_by_district(self, db: AsyncSession, district_id: int, skip: int = 0, limit: int = 100) -> List[Groundwater]:
        """Fetch paginated groundwater records for a district."""
        stmt = select(self.model).filter(self.model.district_id == district_id).offset(skip).limit(limit)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_latest_by_district(self, db: AsyncSession, district_id: int) -> Optional[Groundwater]:
        """Fetch the single latest record for a district."""
        stmt = select(self.model).filter(self.model.district_id == district_id).order_by(desc(self.model.measurement_date)).limit(1)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
        
    async def get_all_by_district_ordered(self, db: AsyncSession, district_id: int) -> List[Groundwater]:
        """Fetch all records for a district ordered by date (Used for legacy analytics)."""
        stmt = select(self.model).filter(self.model.district_id == district_id).order_by(asc(self.model.measurement_date))
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_annual_averages_by_district(self, db: AsyncSession, district_id: int, limit: int = 10) -> List[dict]:
        """
        Calculates the annual average water level directly in PostgreSQL.
        Groups by year and orders chronologically.
        """
        from sqlalchemy import func
        year_col = func.extract('year', self.model.measurement_date).label('year')
        avg_level = func.avg(self.model.water_level).label('avg_level')
        
        stmt = (
            select(year_col, avg_level)
            .filter(self.model.district_id == district_id)
            .group_by(year_col)
            .order_by(desc(year_col))
            .limit(limit)
        )
        
        result = await db.execute(stmt)
        rows = result.all()
        
        # Sort chronologically for the service
        data = [{"year": int(row.year), "avg_level": row.avg_level} for row in rows]
        data.sort(key=lambda x: x['year'])
        return data

groundwater_repository = GroundwaterRepository(Groundwater)
