"""
Custom Exceptions and Error Handling classes for AquaMind AI Frontend.
Declares standardized exception models for API, session state, and validation errors.
"""
from typing import Optional
from app.utils.logger import get_logger

logger = get_logger("aquamind.errors")


class AquaMindError(Exception):
    """
    Base Exception class for all AquaMind AI frontend errors.
    Automatically logs the error message upon initialization.
    """
    def __init__(self, message: str, original_exception: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.message = message
        self.original_exception = original_exception
        
        # Automatically log on instantiation to keep logs detailed
        log_msg = f"{self.__class__.__name__}: {message}"
        if original_exception:
            log_msg += f" | Original Exception: {repr(original_exception)}"
        logger.error(log_msg)


class APIClientError(AquaMindError):
    """
    Raised when an error occurs during HTTP communications with the backend API.
    """
    def __init__(self, message: str, status_code: Optional[int] = None, original_exception: Optional[Exception] = None) -> None:
        super().__init__(message, original_exception)
        self.status_code = status_code


class SessionStateError(AquaMindError):
    """
    Raised when operations in Streamlit session state violate schemas or key definitions.
    """
    pass


class ValidationError(AquaMindError):
    """
    Raised when input validation on frontend forms fails checks.
    """
    pass


class AuthenticationError(AquaMindError):
    """
    Base exception raised for authentication failures.
    """
    pass


class InvalidCredentialsError(AuthenticationError):
    """
    Raised when user provides incorrect username or password.
    """
    pass


class SessionExpiredError(AuthenticationError):
    """
    Raised when the session or access token has expired.
    """
    pass


class TokenError(AuthenticationError):
    """
    Raised when token management or validation issues occur.
    """
    pass

