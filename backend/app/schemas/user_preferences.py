from pydantic import BaseModel, ConfigDict
from uuid import UUID
from typing import Optional
from datetime import datetime

class UserPreferencesUpdate(BaseModel):
    theme: Optional[str] = None
    temperature_unit: Optional[str] = None
    rainfall_unit: Optional[str] = None
    notifications_enabled: Optional[bool] = None
    default_district_id: Optional[int] = None
    language: Optional[str] = None

class UserPreferencesResponse(BaseModel):
    id: UUID
    theme: str
    temperature_unit: str
    rainfall_unit: str
    notifications_enabled: bool
    default_district_id: Optional[int]
    language: str
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
