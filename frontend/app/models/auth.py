"""
Authentication Pydantic Schemas for AquaMind AI Frontend.
Declares requests, responses, and token representations for auth views.
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from uuid import UUID
from app.core.enums import UserRole
from app.models.user import UserResponse


class LoginRequest(BaseModel):
    """User credentials request payload."""
    email: EmailStr = Field(..., description="User account email address")
    password: str = Field(..., description="User login password")


class RegistrationRequest(BaseModel):
    """User signup request payload."""
    name: str = Field(..., description="User full name", min_length=2)
    email: EmailStr = Field(..., description="Target email address")
    password: str = Field(..., description="Account security password", min_length=8)


class TokenResponse(BaseModel):
    """Access token authorization response."""
    access_token: str = Field(..., description="JWT bearer authorization token")
    token_type: str = Field(default="bearer", description="Token type designation")
    expires_in: Optional[int] = Field(default=None, description="Lifetime duration of the token in seconds")
    refresh_token: Optional[str] = Field(default=None, description="JWT refresh authorization token")


class LoginResponse(BaseModel):
    """Payload returned upon successful authentication."""
    tokens: TokenResponse = Field(..., description="Authentication authorization tokens")
    user: UserResponse = Field(..., description="Details of the authenticated user")


class RegisterResponse(BaseModel):
    """Payload returned upon successful user registration."""
    success: bool = Field(default=True, description="Registration status indicator")
    message: str = Field(..., description="Status feedback message")
    user: Optional[UserResponse] = Field(default=None, description="Registered user parameters if successful")


class AuthenticatedUser(BaseModel):
    """Frontend-specific representation of a logged-in session user."""
    id: UUID = Field(..., description="Unique database identifier")
    full_name: str = Field(..., description="Full display name")
    email: EmailStr = Field(..., description="Contact email address")
    role: UserRole = Field(default=UserRole.GUEST, description="Active user RBAC role")
    permissions: List[str] = Field(default=[], description="Granted permissions keys")
