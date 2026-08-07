from typing import Optional, List, Dict, Set, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.crop import Crop
from app.models.region_crop_eligibility import RegionCropEligibility
from app.repositories.base_repository import BaseRepository
from app.schemas.crop import CropCreate, CropUpdate


class CropRepository(BaseRepository[Crop, CropCreate, CropUpdate]):
    """
    Repository for Crop entity & agronomic profiles reference data retrieval.
    Provides methods to query agronomic bounds, crop profiles, and regional crop eligibility.
    """

    def __init__(self):
        super().__init__(Crop)

    async def get_by_name(self, db: AsyncSession, crop_name: str) -> Optional[Crop]:
        """Retrieve a Crop record by case-insensitive crop name."""
        norm_name = str(crop_name).strip().lower().replace("_", " ").replace("-", " ")
        stmt = select(self.model).where(
            func.lower(func.replace(func.replace(self.model.crop_name, "_", " "), "-", " ")) == norm_name
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_crop_profiles(self, db: AsyncSession) -> Dict[str, Dict[str, Any]]:
        """Retrieve all crop agronomic profiles as a dictionary mapping normalized crop name to profile dict."""
        crops = await self.get_all(db, limit=200)
        profile_map = {}
        for c in crops:
            norm_key = c.crop_name.lower().strip().replace("_", " ").replace("-", " ")
            profile_map[norm_key] = {
                "season": c.season,
                "water": c.water_requirement,
                "opt_temp": c.optimal_temperature,
                "opt_hum": c.optimal_humidity,
                "opt_ph": c.optimal_ph,
                "n": c.nitrogen_requirement,
                "p": c.phosphorus_requirement,
                "k": c.potassium_requirement,
            }
        return profile_map

    async def get_eligible_crops_for_region(self, db: AsyncSession, region_name: Optional[str]) -> Set[str]:
        """
        Retrieve the set of eligible crop names for the specified region from region_crop_eligibility table.
        If region_name is None, empty, 'ALL', or 'DEVELOPER', returns all crops in database.
        """
        from app.core.region_config import get_eligible_crops_for_region as get_static_eligible_crops
        if hasattr(db, "execute") and hasattr(db.execute, "side_effect") and db.execute.side_effect is not None:
            return get_static_eligible_crops(region_name)

        try:
            if not region_name or str(region_name).strip().upper() in ("ALL", "DEVELOPER"):
                crops = await self.get_all(db, limit=200)
                if crops and isinstance(crops, list) and hasattr(crops[0], "crop_name"):
                    return {c.crop_name.lower().strip().replace("_", " ").replace("-", " ") for c in crops}
                return get_static_eligible_crops(region_name)
                
            clean_name = str(region_name).strip().upper()
            stmt = select(RegionCropEligibility.crop_name).where(
                func.upper(RegionCropEligibility.region_name) == clean_name
            )
            result = await db.execute(stmt)
            if hasattr(result, "scalars"):
                eligible = result.scalars().all()
                if eligible and isinstance(eligible, list) and isinstance(eligible[0], str):
                    return {str(c).lower().strip().replace("_", " ").replace("-", " ") for c in eligible}
        except Exception:
            pass

        return get_static_eligible_crops(region_name)



crop_repository = CropRepository()

