from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate
from app.schemas.user_preferences import UserPreferencesResponse, UserPreferencesUpdate
from app.schemas.common import MessageResponse
from app.core.security import get_current_active_user
from app.services.user_service import user_service
from app.services.user_preferences_service import user_preferences_service

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user profile.
    """
    return current_user

@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user profile.
    """
    updated_user = await user_service.update_user(db, current_user, update_data)
    return updated_user

@router.get("/me/preferences", response_model=UserPreferencesResponse)
async def get_current_user_preferences(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get the preferences for the current authenticated user.
    """
    return await user_preferences_service.get_preferences(db, current_user.id)

@router.put("/me/preferences", response_model=UserPreferencesResponse)
async def update_current_user_preferences(
    prefs_update: UserPreferencesUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update the preferences for the current authenticated user.
    """
    return await user_preferences_service.update_preferences(db, current_user.id, prefs_update)

@router.delete("/me", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def delete_current_user_profile(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Soft delete current user profile (deactivate account).
    """
    await user_service.soft_delete_user(db, current_user)
    return {"message": "User account has been successfully deactivated."}
