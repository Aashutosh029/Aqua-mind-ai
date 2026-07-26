import uuid
import secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi.security import OAuth2PasswordRequestForm

from app.models.user import User
from app.schemas.user import UserCreate
from app.schemas.token import Token
from app.core.config import settings
from app.core.password import hash_password, verify_password
from app.core.jwt import create_access_token, create_refresh_token, verify_token
from app.core.exceptions import DuplicateResourceError, AuthenticationError, EntityNotFoundError
from app.core.logger import logger
from app.services.email_service import email_service

class AuthService:
    @staticmethod
    async def register_user(db: AsyncSession, user_in: UserCreate) -> User:
        """
        Register a new user after verifying that the email is unique.
        """
        stmt = select(User).where(User.email == user_in.email)
        result = await db.execute(stmt)
        if result.scalar_one_or_none():
            raise DuplicateResourceError("User with this email already exists.")
        
        new_user = User(
            email=user_in.email,
            full_name=user_in.full_name,
            profile_image=user_in.profile_image,
            password_hash=hash_password(user_in.password)
        )
        
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        return new_user

    @staticmethod
    async def login_user(db: AsyncSession, form_data: OAuth2PasswordRequestForm) -> Token:
        """
        Authenticate a user by email and password, returning tokens.
        """
        stmt = select(User).where(User.email == form_data.username)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user or not verify_password(form_data.password, user.password_hash):
            raise AuthenticationError("Incorrect email or password")
            
        if not user.is_active:
            raise AuthenticationError("Inactive user")
            
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            refresh_token=refresh_token
        )

    @staticmethod
    async def refresh_user_token(db: AsyncSession, refresh_token: str) -> Token:
        """
        Verify a refresh token and issue new access & refresh tokens.
        """
        user_id = verify_token(refresh_token, is_refresh=True)
        if not user_id:
            raise AuthenticationError("Invalid or expired refresh token")
            
        try:
            user_uuid = uuid.UUID(user_id)
        except ValueError:
            raise AuthenticationError("Invalid or expired refresh token")
            
        stmt = select(User).where(User.id == user_uuid)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise AuthenticationError("User not found or inactive")
            
        new_access_token = create_access_token(subject=user.id)
        new_refresh_token = create_refresh_token(subject=user.id)
        
        return Token(
            access_token=new_access_token,
            token_type="bearer",
            refresh_token=new_refresh_token
        )

    # In-memory OTP cache store: email -> {"otp": str, "expires_at": datetime}
    _otp_store = {}

    @classmethod
    async def forgot_password(cls, db: AsyncSession, email: str) -> None:
        """
        Generates OTP and triggers email dispatch.
        Returns silently if account is not found or inactive to prevent user enumeration attacks.
        """
        logger.info(f"[AUTH PROCESS] Password reset requested for: {email}")
        
        # 1. Lookup user
        stmt = select(User).where(User.email == email)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            logger.warning(f"[AUTH PROCESS] Password reset requested for non-existent or inactive email: {email}")
            # Silently return to prevent account enumeration
            return

        # 2. Generate secure 6-digit OTP
        otp = "".join(secrets.choice("0123456789") for _ in range(6))
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
        
        # 3. Store OTP (invalidating previous ones)
        cls._otp_store[email] = {
            "otp": otp,
            "expires_at": expires_at
        }
        logger.info(f"[AUTH PROCESS] OTP generated and stored for: {email}")
        
        # Plaintext OTP logged strictly in DEBUG_MODE for local testing
        if settings.DEBUG_MODE:
            logger.info(f"[AUTH PROCESS] [DEVELOPMENT FALLBACK] Generated OTP for {email} is: {otp}")

        # 4. Trigger Email Transmission
        try:
            email_service.send_otp_email(recipient_email=email, otp=otp)
            logger.info(f"[AUTH PROCESS] Password reset OTP sent successfully via SMTP to: {email}")
        except Exception as e:
            logger.error(f"[AUTH PROCESS] SMTP execution failed for {email}: {e}")
            pass

    @classmethod
    def verify_otp(cls, email: str, otp: str) -> bool:
        """
        Validates an OTP code for an email. Returns True if valid, raises error otherwise.
        """
        logger.info(f"[AUTH PROCESS] Verifying OTP for: {email}")
        entry = cls._otp_store.get(email)
        
        if not entry:
            logger.warning(f"[AUTH PROCESS] OTP verification failed (no entry) for: {email}")
            raise AuthenticationError("No verification session found. Please request a new code.")
            
        if datetime.now(timezone.utc) > entry["expires_at"]:
            cls._otp_store.pop(email, None)  # Clean up expired entry
            logger.warning(f"[AUTH PROCESS] OTP expired for: {email}")
            raise AuthenticationError("Verification code has expired. Please request a new one.")
            
        if entry["otp"] != otp:
            logger.warning(f"[AUTH PROCESS] OTP mismatch for: {email}")
            raise AuthenticationError("Invalid verification code. Please try again.")
            
        logger.info(f"[AUTH PROCESS] OTP verified successfully for: {email}")
        return True

    @classmethod
    async def reset_password(cls, db: AsyncSession, email: str, otp: str, new_password: str) -> None:
        """
        Verifies OTP and resets user password in database.
        """
        # 1. Verify OTP
        cls.verify_otp(email, otp)
        
        # 2. Find User
        stmt = select(User).where(User.email == email)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise EntityNotFoundError("User not found or inactive.")
            
        # 3. Update password (hashed once)
        user.password_hash = hash_password(new_password)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        
        # 4. Clean up OTP store
        cls._otp_store.pop(email, None)
        logger.info(f"[AUTH PROCESS] Password updated and database committed for: {email}")

auth_service = AuthService()
