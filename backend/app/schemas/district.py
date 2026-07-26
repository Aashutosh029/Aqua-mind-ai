import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

class DistrictBase(BaseModel):
    district_name: str = Field(..., min_length=2, max_length=100)
    state: str = Field(default="Rajasthan")
    latitude: Optional[float] = Field(default=None)
    longitude: Optional[float] = Field(default=None)

    @field_validator("district_name")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()

class DistrictCreate(DistrictBase):
    pass

class DistrictUpdate(BaseModel):
    district_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    state: Optional[str] = Field(default=None)
    latitude: Optional[float] = Field(default=None)
    longitude: Optional[float] = Field(default=None)

    @field_validator("district_name")
    @classmethod
    def strip_whitespace(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return v.strip()
        return v

class DistrictResponse(DistrictBase):
    id: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
