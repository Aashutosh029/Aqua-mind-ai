from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.schemas.user import UserUpdate, UserCreate
from app.core.password import hash_password
from app.services.base_service import BaseService
from app.core.exceptions import DuplicateResourceError

class UserService(BaseService[User, UserCreate, UserUpdate]):
    async def update_user(self, db: AsyncSession, user: User, update_data: UserUpdate, commit: bool = True) -> User:
        """
        Update a user's details, enforcing email uniqueness.
        """
        update_dict = update_data.model_dump(exclude_unset=True)
        
        if "email" in update_dict:
            # Check if email is already taken by another user
            stmt = select(User).where(User.email == update_dict["email"], User.id != user.id)
            result = await db.execute(stmt)
            if result.scalar_one_or_none():
                raise DuplicateResourceError("Email already in use by another account.")

        if "password" in update_dict:
            update_dict["password_hash"] = hash_password(update_dict.pop("password"))
            
        for key, value in update_dict.items():
            setattr(user, key, value)
            
        db.add(user)
        if commit:
            await db.commit()
            await db.refresh(user)
        return user

    async def soft_delete_user(self, db: AsyncSession, user: User, commit: bool = True) -> None:
        """
        Soft delete a user by deactivating their account.
        """
        user.is_active = False
        db.add(user)
        if commit:
            await db.commit()

user_service = UserService(User)
