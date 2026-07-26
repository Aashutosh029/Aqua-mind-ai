"""
Common Pydantic Schemas for AquaMind AI Frontend.
Includes geolocation coordinates and pagination parameters.
"""
from pydantic import BaseModel, Field


class Coordinates(BaseModel):
    """Geographical coordinate coordinates representation."""
    latitude: float = Field(..., description="Latitude coordinate", ge=-90.0, le=90.0)
    longitude: float = Field(..., description="Longitude coordinate", ge=-180.0, le=180.0)


class PaginationRequest(BaseModel):
    """Common request layout for listings page indexes."""
    page: int = Field(default=1, description="Page index", ge=1)
    page_size: int = Field(default=10, description="Items limit per page", ge=1, le=100)
