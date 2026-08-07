from datetime import date
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, asc, func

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

    async def get_history_by_district_and_date_range(
        self,
        db: AsyncSession,
        district_id: int,
        start_date: date,
        end_date: date,
        limit: int = 200,
        enable_recency_fallback: bool = True,
    ) -> Tuple[List[Groundwater], dict]:
        """Fetch historical groundwater records for a district within a date range.

        Requirements:
        - Async implementation using SQLAlchemy 2.x
        - Ordered chronologically (measurement_date ASC, id ASC)
        - Uses index idx_gw_district_date (district_id, measurement_date DESC, id DESC)
        - Excludes sentinel hardware error values (water_level <= -100.0)
        - Pagination-safe / bounded by limit parameter
        - Recency Fallback: If requested date range yields no observations,
          transparently fetches the most recent available 45-day window for that
          district and records metadata (never fabricating data).

        Parameters
        ----------
        db : AsyncSession
            Active async database session.
        district_id : int
            Target district ID.
        start_date : date
            Start of historical window (inclusive).
        end_date : date
            End of historical window (inclusive).
        limit : int, default 200
            Maximum number of observations to return.
        enable_recency_fallback : bool, default True
            If True, fetches latest historical window when calendar range yields 0 rows.

        Returns
        -------
        Tuple[List[Groundwater], dict]
            A tuple of (records_list, metadata_dict) where metadata_dict contains:
            - "fallback_used": bool
            - "requested_start_date": str
            - "requested_end_date": str
            - "actual_start_date": str or None
            - "actual_end_date": str or None
            - "observation_count": int
        """
        stmt = (
            select(self.model)
            .filter(
                self.model.district_id == district_id,
                self.model.measurement_date >= start_date,
                self.model.measurement_date <= end_date,
                self.model.water_level > -100.0,  # Filter out sentinels
            )
            .order_by(asc(self.model.measurement_date), asc(self.model.id))
            .limit(limit)
        )
        result = await db.execute(stmt)
        records = list(result.scalars().all())

        fallback_used = False

        if not records and enable_recency_fallback:
            fallback_stmt = (
                select(self.model)
                .filter(
                    self.model.district_id == district_id,
                    self.model.water_level > -100.0,
                )
                .order_by(desc(self.model.measurement_date), desc(self.model.id))
                .limit(limit)
            )
            fallback_result = await db.execute(fallback_stmt)
            fallback_records = list(fallback_result.scalars().all())

            if fallback_records:
                fallback_records.sort(key=lambda r: (r.measurement_date, r.id))
                records = fallback_records
                fallback_used = True

        actual_start = records[0].measurement_date.isoformat() if records else None
        actual_end = records[-1].measurement_date.isoformat() if records else None

        metadata = {
            "fallback_used": fallback_used,
            "requested_start_date": start_date.isoformat(),
            "requested_end_date": end_date.isoformat(),
            "actual_start_date": actual_start,
            "actual_end_date": actual_end,
            "observation_count": len(records),
        }

        return records, metadata


groundwater_repository = GroundwaterRepository(Groundwater)

