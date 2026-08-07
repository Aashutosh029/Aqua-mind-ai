from typing import Optional, List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.agro_climatic_zone import AgroClimaticZone
from app.models.region_crop_eligibility import RegionCropEligibility


class KnowledgeRepository:
    """
    Repository for domain knowledge reference tables (Agro-Climatic Zones, Regional Eligibility).
    """

    async def get_all_agro_climatic_zones(self, db: AsyncSession) -> List[AgroClimaticZone]:
        """Retrieve all Agro-Climatic Zones."""
        stmt = select(AgroClimaticZone).order_by(AgroClimaticZone.zone_code)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_zone_by_code(self, db: AsyncSession, zone_code: str) -> Optional[AgroClimaticZone]:
        """Retrieve an Agro-Climatic Zone by zone code (e.g. 'I-A', 'II-B')."""
        stmt = select(AgroClimaticZone).where(AgroClimaticZone.zone_code == zone_code.strip())
        result = await db.execute(stmt)
        return result.scalar_one_or_none()


knowledge_repository = KnowledgeRepository()
