"""
Authentication Service Layer for AquaMind AI Frontend.
Communicates with the backend REST authorization endpoints via APIClient.
"""
from typing import Optional
from app.services.api_client import APIClient
from app.models.auth import (
    LoginRequest, LoginResponse, RegistrationRequest, 
    RegisterResponse, TokenResponse
)
from app.models.user import UserResponse
from app.utils.errors import APIClientError


class AuthService:
    """
    Handles network requests for user authentication and session updates.
    """
    def __init__(self, api_client: APIClient) -> None:
        """
        Initializes service with the central API client.
        """
        self.api_client = api_client

    def login(self, request: LoginRequest) -> LoginResponse:
        """
        Submits credentials to backend oauth login, then loads profile details.
        
        Args:
            request: Login parameters (email, password).
            
        Returns:
            LoginResponse containing access token and user profile details.
        """
        # OAuth2 password flow expects form data with 'username' holding the email
        form_data = {
            "username": request.email,
            "password": request.password
        }
        
        # 1. Execute login to get tokens
        res = self.api_client.post("auth/login", data=form_data)
        token_data = res.data
        
        tokens = TokenResponse(
            access_token=token_data.get("access_token"),
            token_type=token_data.get("token_type", "bearer"),
            refresh_token=token_data.get("refresh_token")
        )
        
        # 2. Immediately load active user details using the new access token
        user = self.get_current_user(tokens.access_token)
        
        return LoginResponse(tokens=tokens, user=user)

    def register(self, request: RegistrationRequest) -> RegisterResponse:
        """
        Registers a new user account.
        
        Args:
            request: Registration parameters (name, email, password).
            
        Returns:
            RegisterResponse indicating registration status.
        """
        json_payload = {
            "email": request.email,
            "full_name": request.name,
            "password": request.password
        }
        
        res = self.api_client.post("auth/register", json_data=json_payload)
        user_data = res.data
        
        user_response = UserResponse(
            id=user_data.get("id"),
            full_name=user_data.get("full_name"),
            email=user_data.get("email"),
            role=user_data.get("role"),
            is_active=user_data.get("is_active", True),
            is_verified=user_data.get("is_verified", False)
        )
        
        return RegisterResponse(
            success=True,
            message="User registration successful. You can now log in.",
            user=user_response
        )

    def logout(self, token: str) -> None:
        """
        Informs the backend to invalidate the active token session.
        
        Args:
            token: Active access bearer token.
        """
        self.api_client.post("auth/logout", token=token)

    def refresh_token(self, refresh_token: str) -> TokenResponse:
        """
        Submits the refresh token to retrieve a new active access token.
        
        Args:
            refresh_token: Active refresh token signature.
            
        Returns:
            TokenResponse containing updated tokens.
        """
        json_payload = {"refresh_token": refresh_token}
        res = self.api_client.post("auth/refresh", json_data=json_payload)
        token_data = res.data
        
        return TokenResponse(
            access_token=token_data.get("access_token"),
            token_type=token_data.get("token_type", "bearer"),
            refresh_token=token_data.get("refresh_token") or refresh_token
        )

    def get_current_user(self, token: str) -> UserResponse:
        """
        Fetches full profile information matching the active token.
        
        Args:
            token: Access bearer token.
            
        Returns:
            UserResponse profile metadata.
        """
        res = self.api_client.get("users/me", token=token)
        user_data = res.data
        
        return UserResponse(
            id=user_data.get("id"),
            full_name=user_data.get("full_name"),
            email=user_data.get("email"),
            role=user_data.get("role"),
            is_active=user_data.get("is_active", True),
            is_verified=user_data.get("is_verified", False)
        )

    def forgot_password(self, email: str) -> bool:
        """
        Requests the backend to generate and send an OTP to the email address.
        """
        payload = {"email": email}
        res = self.api_client.post("auth/forgot-password", json_data=payload)
        return res.is_success

    def verify_otp(self, email: str, otp: str) -> bool:
        """
        Submits the OTP for validation.
        """
        payload = {"email": email, "otp": otp}
        res = self.api_client.post("auth/verify-otp", json_data=payload)
        return res.is_success

    def reset_password(self, email: str, otp: str, new_password: str) -> bool:
        """
        Submits the new password along with the verified OTP.
        """
        payload = {
            "email": email,
            "otp": otp,
            "new_password": new_password
        }
        res = self.api_client.post("auth/reset-password", json_data=payload)
        return res.is_success
