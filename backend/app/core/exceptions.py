from datetime import datetime, timezone
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from jose import JWTError
from pydantic import ValidationError

def create_error_response(request: Request, message: str, error_type: str, status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "message": message,
            "error": error_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": request.url.path
        }
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError | ValidationError):
    message = "Validation error"
    if hasattr(exc, "errors"):
        errors = exc.errors()
        if errors:
            msg_list = []
            for e in errors:
                loc = ".".join(str(loc) for loc in e.get("loc", []))
                msg_list.append(f"{loc}: {e.get('msg')}")
            message = " | ".join(msg_list)
            
    return create_error_response(
        request, 
        message=message, 
        error_type="ValidationError", 
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
    )

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return create_error_response(
        request,
        message=str(exc.detail),
        error_type="HTTPException",
        status_code=exc.status_code
    )

async def integrity_error_handler(request: Request, exc: IntegrityError):
    return create_error_response(
        request,
        message="A database integrity constraint was violated. Resource may already exist.",
        error_type="IntegrityError",
        status_code=status.HTTP_409_CONFLICT
    )

async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
    return create_error_response(
        request,
        message="A database error occurred.",
        error_type="SQLAlchemyError",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
    )

async def jwt_error_handler(request: Request, exc: JWTError):
    return create_error_response(
        request,
        message="Invalid or expired token.",
        error_type="JWTError",
        status_code=status.HTTP_401_UNAUTHORIZED
    )

async def unhandled_exception_handler(request: Request, exc: Exception):
    return create_error_response(
        request,
        message="An unexpected error occurred.",
        error_type="InternalServerError",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
    )


# Custom Domain Exceptions
class DomainError(Exception):
    """Base exception class for all domain/business logic errors."""
    pass

class EntityNotFoundError(DomainError):
    """Raised when a requested resource is not found."""
    pass

class AuthenticationError(DomainError):
    """Raised when authentication credentials fail, or user is inactive."""
    pass

class DuplicateResourceError(DomainError):
    """Raised when a resource duplicate constraint is violated (e.g., existing email)."""
    pass

class RecommendationError(DomainError):
    """Raised when crop/water recommendation generation fails."""
    pass

class DomainValidationError(DomainError):
    """Raised when input fails domain level validation rules."""
    pass

class WeatherIntegrationError(DomainError):
    """Raised when live weather retrieval from OpenWeather fails."""
    def __init__(self, message: str, status_code: int = 502):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# Domain Exception Handlers
async def domain_not_found_handler(request: Request, exc: EntityNotFoundError):
    return create_error_response(
        request,
        message=str(exc),
        error_type="EntityNotFoundError",
        status_code=status.HTTP_404_NOT_FOUND
    )

async def domain_authentication_handler(request: Request, exc: AuthenticationError):
    return create_error_response(
        request,
        message=str(exc),
        error_type="AuthenticationError",
        status_code=status.HTTP_401_UNAUTHORIZED
    )

async def domain_duplicate_handler(request: Request, exc: DuplicateResourceError):
    return create_error_response(
        request,
        message=str(exc),
        error_type="DuplicateResourceError",
        status_code=status.HTTP_409_CONFLICT
    )

async def domain_recommendation_handler(request: Request, exc: RecommendationError):
    return create_error_response(
        request,
        message=str(exc),
        error_type="RecommendationError",
        status_code=status.HTTP_400_BAD_REQUEST
    )

async def domain_validation_handler(request: Request, exc: DomainValidationError):
    return create_error_response(
        request,
        message=str(exc),
        error_type="DomainValidationError",
        status_code=status.HTTP_400_BAD_REQUEST
    )

async def domain_weather_integration_handler(request: Request, exc: WeatherIntegrationError):
    return create_error_response(
        request,
        message=exc.message,
        error_type="WeatherIntegrationError",
        status_code=exc.status_code
    )


def setup_exception_handlers(app):
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
    app.add_exception_handler(JWTError, jwt_error_handler)
    
    # Register Domain Exception Handlers
    app.add_exception_handler(EntityNotFoundError, domain_not_found_handler)
    app.add_exception_handler(AuthenticationError, domain_authentication_handler)
    app.add_exception_handler(DuplicateResourceError, domain_duplicate_handler)
    app.add_exception_handler(RecommendationError, domain_recommendation_handler)
    app.add_exception_handler(DomainValidationError, domain_validation_handler)
    app.add_exception_handler(WeatherIntegrationError, domain_weather_integration_handler)
    
    app.add_exception_handler(Exception, unhandled_exception_handler)

