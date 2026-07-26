"""
Authentication Module Bootstrapper for AquaMind AI.
Initializes the HTTP api_client, AuthService, and AuthManager singletons.
"""
from app.services.api_client import APIClient
from app.config.settings import settings
from app.auth.auth_service import AuthService
from app.auth.auth_manager import AuthManager

# Create API client instance targeting the backend auth URL
_client = APIClient(
    base_url=settings.BACKEND_API_URL,
    timeout_seconds=settings.REQUEST_TIMEOUT
)

# Instantiate auth services
auth_service = AuthService(api_client=_client)
auth_manager = AuthManager(auth_service=auth_service)
