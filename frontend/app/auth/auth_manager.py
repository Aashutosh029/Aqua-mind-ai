"""
Central Authentication Manager for AquaMind AI Frontend.
Orchestrates login flow, logout operations, token refresh, and synchronizes session states.
"""
from typing import Optional, Dict, Any
from uuid import UUID
from app.auth.auth_service import AuthService
from app.auth.token_storage import token_storage
from app.state.session_state import session_state, SessionKeys
from app.models.auth import LoginRequest, RegistrationRequest, AuthenticatedUser, TokenResponse
from app.models.user import UserResponse
from app.core.permissions import ROLE_PERMISSIONS
from app.utils.logger import get_logger

logger = get_logger("aquamind.auth_manager")


class AuthManager:
    """
    Manages active session context and orchestrates login/logout states.
    """
    def __init__(self, auth_service: AuthService) -> None:
        self.auth_service = auth_service

    def login(self, email: str, password: str, remember_me: bool = False) -> bool:
        """
        Executes login request, saves tokens to storage, and syncs session state.
        
        Args:
            email: Account email.
            password: Account password.
            remember_me: Save login details.
            
        Returns:
            bool: True if successfully authenticated.
        """
        try:
            request = LoginRequest(email=email, password=password)
            response = self.auth_service.login(request)
            
            # 1. Save tokens to storage
            token_storage.save_token(
                token=response.tokens.access_token,
                refresh_token=response.tokens.refresh_token
            )
            
            # 2. Build Authenticated User model
            user: UserResponse = response.user
            permissions = list(ROLE_PERMISSIONS.get(user.role, set()))
            
            auth_user = AuthenticatedUser(
                id=user.id,
                full_name=user.full_name,
                email=user.email,
                role=user.role,
                permissions=permissions
            )
            
            # 3. Synchronize Session State
            session_state.current_user = auth_user.model_dump()
            session_state.auth_token = response.tokens.access_token
            
            logger.info(f"User '{email}' successfully logged in with role '{user.role.value}'.")
            return True
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            self.logout()
            raise e

    def register(self, name: str, email: str, password: str) -> bool:
        """
        Registers a new user account.
        
        Args:
            name: Full name.
            email: Account email.
            password: Security password.
            
        Returns:
            bool: True if registration was successful.
        """
        try:
            request = RegistrationRequest(name=name, email=email, password=password)
            response = self.auth_service.register(request)
            return response.success
        except Exception as e:
            logger.error(f"Registration failed: {e}")
            raise e

    def logout(self) -> None:
        """
        Clears tokens from storage and resets the session state parameters.
        Redirects application to the landing page.
        """
        token = token_storage.load_token()
        if token:
            try:
                self.auth_service.logout(token)
            except Exception as e:
                logger.warning(f"Error during logout API call: {e}")
                
        token_storage.clear_tokens()
        session_state.reset()
        session_state.set(SessionKeys.SELECTED_PAGE, "landing")
        logger.info("Session logged out and cleared successfully.")

    def check_auth_session(self) -> bool:
        """
        Checks storage and auto-logs in user. 
        Refreshes access token if it is expired but a valid refresh token exists.
        
        Returns:
            bool: True if session is authenticated.
        """
        if session_state.is_authenticated:
            return True

        access_token = token_storage.load_token()
        refresh_token = token_storage.load_refresh_token()

        if not access_token:
            return False

        # 1. Handle token expiration and automatic refreshing
        if token_storage.is_token_expired():
            if refresh_token:
                try:
                    logger.info("Access token is expired. Attempting token refresh...")
                    tokens: TokenResponse = self.auth_service.refresh_token(refresh_token)
                    
                    token_storage.save_token(
                        token=tokens.access_token,
                        refresh_token=tokens.refresh_token
                    )
                    access_token = tokens.access_token
                    logger.info("Access token refreshed successfully.")
                except Exception as e:
                    logger.error(f"Token refresh failed: {e}")
                    self.logout()
                    return False
            else:
                logger.info("Access token is expired and no refresh token is present.")
                self.logout()
                return False

        # 2. Synchronize current user session details
        try:
            user_info: UserResponse = self.auth_service.get_current_user(access_token)
            permissions = list(ROLE_PERMISSIONS.get(user_info.role, set()))
            
            auth_user = AuthenticatedUser(
                id=user_info.id,
                full_name=user_info.full_name,
                email=user_info.email,
                role=user_info.role,
                permissions=permissions
            )
            
            session_state.current_user = auth_user.model_dump()
            session_state.auth_token = access_token
            return True
        except Exception as e:
            logger.error(f"Failed to synchronize user session profile: {e}")
            self.logout()
            return False

    def forgot_password(self, email: str) -> bool:
        """
        Submits password recovery request to the authentication service.
        """
        try:
            return self.auth_service.forgot_password(email)
        except Exception as e:
            logger.error(f"Forgot password request failed: {e}")
            raise e

    def verify_otp(self, email: str, otp: str) -> bool:
        """
        Submits OTP code validation request to the authentication service.
        """
        try:
            return self.auth_service.verify_otp(email, otp)
        except Exception as e:
            logger.error(f"OTP verification request failed: {e}")
            raise e

    def reset_password(self, email: str, otp: str, new_password: str) -> bool:
        """
        Submits new password update request to the authentication service.
        """
        try:
            return self.auth_service.reset_password(email, otp, new_password)
        except Exception as e:
            logger.error(f"Password reset request failed: {e}")
            raise e
