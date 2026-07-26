"""
User Management and Profile Schemas for AquaMind AI Frontend.
Includes properties representing user information, roles, and status codes.
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Union
from uuid import UUID
from app.core.enums import UserRole


class UserResponse(BaseModel):
    """User account parameters response payload matching backend schema."""
    id: UUID = Field(..., description="Unique database identifier")
    full_name: str = Field(..., description="User full name")
    email: EmailStr = Field(..., description="User registered email address")
    role: UserRole = Field(default=UserRole.GUEST, description="Active user RBAC role")
    is_active: bool = Field(default=True, description="Account status indicator")
    is_verified: bool = Field(default=False, description="Verification status indicator")


class ProfileUpdateRequest(BaseModel):
    """User profile update request payload."""
    full_name: Optional[str] = Field(default=None, description="Updated full name")
    email: Optional[EmailStr] = Field(default=None, description="Updated email address")
    password: Optional[str] = Field(default=None, description="Updated password", min_length=8)


class PasswordChangeRequest(BaseModel):
    """Password update request payload."""
    current_password: str = Field(..., description="Current verification password")
    new_password: str = Field(..., description="Proposed new password", min_length=8)
