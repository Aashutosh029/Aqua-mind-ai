from fastapi import APIRouter, Depends, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, ForgotPasswordRequest, VerifyOTPRequest, ResetPasswordRequest
from app.schemas.token import Token
from app.schemas.common import MessageResponse
from app.services.auth_service import auth_service
from app.core.security import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    """
    Register a new user.
    """
    return await auth_service.register_user(db=db, user_in=user_in)

@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: AsyncSession = Depends(get_db)
):
    """
    OAuth2 compatible token login. Get an access token for future requests.
    Note: For Swagger UI authorization, this requires Form data (username & password).
    The 'username' field should contain the user's email.
    """
    return await auth_service.login_user(db=db, form_data=form_data)

@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str = Body(..., embed=True), 
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using a valid refresh token.
    Expects a JSON body: {"refresh_token": "your_token"}
    """
    return await auth_service.refresh_user_token(db=db, refresh_token=refresh_token)

@router.post("/logout", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def logout(current_user: User = Depends(get_current_user)):
    """
    Logout endpoint. Client deletes access and refresh tokens from storage.
    """
    return {"message": "Successfully logged out. Please remove the token from your client."}

@router.post("/forgot-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def forgot_password(
    req: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Generates and sends a 6-digit OTP code to the requested email address.
    Returns a generic security message to prevent user account enumeration.
    """
    await auth_service.forgot_password(db=db, email=req.email)
    return {"message": "If an account exists for this email, a verification code has been sent."}

@router.post("/verify-otp", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def verify_otp(
    req: VerifyOTPRequest
):
    """
    Validates the 6-digit OTP code.
    """
    auth_service.verify_otp(email=req.email, otp=req.otp)
    return {"message": "Code verified successfully!"}

@router.post("/reset-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def reset_password(
    req: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Resets the password if the OTP code is valid.
    """
    await auth_service.reset_password(db=db, email=req.email, otp=req.otp, new_password=req.new_password)
    return {"message": "Password reset successfully!"}
