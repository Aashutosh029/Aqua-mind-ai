"""
Centralized Configuration Module for AquaMind AI Frontend.
Defines application metadata, constants, and settings loaded from environmental variables.
"""
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class FrontendSettings(BaseSettings):
    """
    Frontend Settings Model.
    Loads values from environment variables and maps them to clean attributes.
    """
    # Application Metadata
    PROJECT_NAME: str = Field(default="AquaMind AI", description="The name of the application")
    VERSION: str = Field(default="1.0.0", description="The application version")
    AUTHOR: str = Field(default="AquaMind Team", description="The application author")
    
    # Page Configurations
    PAGE_TITLE: str = Field(default="AquaMind AI - Decision Support", description="Title shown in browser tab")
    PAGE_ICON: str = Field(default="💧", description="Favicon icon for browser tab")
    LAYOUT: str = Field(default="wide", description="Streamlit page layout (centered or wide)")
    INITIAL_SIDEBAR_STATE: str = Field(default="collapsed", description="Initial sidebar state")

    # API Connection Settings
    BACKEND_API_URL: str = Field(
        default="http://localhost:8000/api/v1",
        description="Base URL for backend REST service endpoints"
    )
    REQUEST_TIMEOUT: int = Field(default=10, description="Default timeout in seconds for API requests")

    # Environment & Logging
    ENVIRONMENT: str = Field(default="development", description="Current environment (development, staging, production)")
    DEBUG_MODE: bool = Field(default=True, description="Enable verbose logs and frontend debug details")
    LOG_LEVEL: str = Field(default="INFO", description="Standard logging level (DEBUG, INFO, WARNING, ERROR)")
    LOG_FILE_PATH: Optional[str] = Field(default="logs/frontend.log", description="Path to output log file")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def is_development(self) -> bool:
        """Returns True if the application is in development environment."""
        return self.ENVIRONMENT.lower() in ("dev", "development", "local")


# Instantiate centralized settings singleton
settings = FrontendSettings()
