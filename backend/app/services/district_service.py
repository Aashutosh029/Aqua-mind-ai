from sqlalchemy.ext.asyncio import AsyncSession
from app.models.district import District
from app.schemas.district import DistrictCreate, DistrictUpdate
from app.services.base_service import BaseService

class DistrictService(BaseService[District, DistrictCreate, DistrictUpdate]):
    async def create_district(self, db: AsyncSession, obj_in: DistrictCreate) -> District:
        return await self.create(db=db, obj_in=obj_in)

    async def get_district(self, db: AsyncSession, district_id: int) -> District:
        return await self.get(db=db, id=district_id)

    async def get_all_districts(self, db: AsyncSession, skip: int = 0, limit: int = 100) -> list[District]:
        return await self.get_all(db=db, skip=skip, limit=limit)

    async def update_district(self, db: AsyncSession, district_id: int, obj_in: DistrictUpdate) -> District:
        return await self.update(db=db, id=district_id, obj_in=obj_in)

    async def delete_district(self, db: AsyncSession, district_id: int) -> District:
        return await self.delete(db=db, id=district_id)

district_service = DistrictService(District)
