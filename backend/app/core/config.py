import sys
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from app.core.logger import logger

class Settings(BaseSettings):
    """
    Application Settings class.
    Reads environment variables from a .env file using python-dotenv behavior.
    """
    # Application
    PROJECT_NAME: str = "AquaMind AI"
    API_VERSION: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG_MODE: bool = True

    # CORS
    BACKEND_CORS_ORIGINS: list[str] = ["*"]
    
    # Security
    # Field(...) marks these as required with no default value
    SECRET_KEY: str = Field(..., description="Secret key for cryptographic operations")
    JWT_SECRET_KEY: str = Field(..., description="Secret key for JWT access tokens")
    JWT_REFRESH_SECRET: str = Field(..., description="Secret key for JWT refresh tokens")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    # Database
    DATABASE_URL: str = Field(..., description="Database connection URL")

    # SMTP Settings
    SMTP_HOST: str = Field(default="smtp.mailtrap.io", description="SMTP server host")
    SMTP_PORT: int = Field(default=587, description="SMTP server port")
    SMTP_USERNAME: str = Field(default="mock_username", description="SMTP server username")
    SMTP_PASSWORD: str = Field(default="mock_password", description="SMTP server password")
    SMTP_FROM_EMAIL: str = Field(default="noreply@aquamind.io", description="Sender email address for SMTP messages")

    OPENWEATHER_API_KEY: str = Field(default="YOUR_OPENWEATHER_API_KEY", description="API Key for OpenWeather")
    WEATHER_CACHE_MINUTES: int = Field(default=5, description="Weather cache expiry in minutes")

    # Gemini Integration
    GEMINI_API_KEY: str = Field(default="YOUR_GEMINI_API_KEY", description="Google Gemini API Key")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    def is_development(self) -> bool:
        """Returns True if the application is running in a development environment."""
        return self.ENVIRONMENT.lower() in ("dev", "development", "local")

    def is_production(self) -> bool:
        """Returns True if the application is running in a production environment."""
        return self.ENVIRONMENT.lower() in ("prod", "production")

def get_settings() -> Settings:
    """
    Validates required environment variables during application startup.
    Raises clear errors and logs safely if validation fails.
    """
    try:
        return Settings()
    except ValidationError as e:
        # Safely extract the names of missing or invalid fields
        error_fields = []
        for error in e.errors():
            loc = error.get("loc")
            if loc:
                error_fields.append(str(loc[0]))
            
        error_msg = f"Configuration Error: Invalid or missing environment variables: {', '.join(error_fields)}."
        
        # Log the error safely without exposing actual values
        logger.error(error_msg)
        logger.error("Please ensure all required variables are set in your .env file or system environment.")
        
        # Stop startup securely
        sys.exit(1)

# Validate and instantiate settings immediately at startup
settings = get_settings()
