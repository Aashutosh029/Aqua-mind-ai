from sqlalchemy.ext.asyncio import AsyncSession
from app.models.crop import Crop
from app.schemas.crop import CropCreate, CropUpdate
from app.services.base_service import BaseService

class CropService(BaseService[Crop, CropCreate, CropUpdate]):
    async def create_crop(self, db: AsyncSession, obj_in: CropCreate) -> Crop:
        return await self.create(db=db, obj_in=obj_in)

    async def get_crop(self, db: AsyncSession, crop_id: int) -> Crop:
        return await self.get(db=db, id=crop_id)

    async def get_all_crops(self, db: AsyncSession, skip: int = 0, limit: int = 100) -> list[Crop]:
        return await self.get_all(db=db, skip=skip, limit=limit)

    async def update_crop(self, db: AsyncSession, crop_id: int, obj_in: CropUpdate) -> Crop:
        return await self.update(db=db, id=crop_id, obj_in=obj_in)

    async def delete_crop(self, db: AsyncSession, crop_id: int) -> Crop:
        return await self.delete(db=db, id=crop_id)

crop_service = CropService(Crop)
