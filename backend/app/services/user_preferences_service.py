from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from app.models.user_preferences import UserPreferences
from app.schemas.user_preferences import UserPreferencesUpdate

class UserPreferencesService:
    async def get_preferences(self, db: AsyncSession, user_id: UUID) -> UserPreferences:
        stmt = select(UserPreferences).filter(UserPreferences.user_id == user_id)
        result = await db.execute(stmt)
        prefs = result.scalar_one_or_none()
        
        if not prefs:
            prefs = UserPreferences(user_id=user_id)
            db.add(prefs)
            await db.commit()
            await db.refresh(prefs)
            
        return prefs

    async def update_preferences(self, db: AsyncSession, user_id: UUID, update_data: UserPreferencesUpdate) -> UserPreferences:
        prefs = await self.get_preferences(db, user_id)
        
        update_dict = update_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(prefs, key, value)
            
        await db.commit()
        await db.refresh(prefs)
        return prefs

user_preferences_service = UserPreferencesService()
