import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

class CropBase(BaseModel):
    crop_name: str = Field(..., min_length=1, max_length=100, description="Name of the crop")
    season: str = Field(..., min_length=1, max_length=50, description="Growing season (e.g. Kharif, Rabi, Zaid, Perennial)")
    water_requirement: float = Field(..., gt=0, description="Water requirement in mm")

    model_config = ConfigDict(str_strip_whitespace=True)

class CropCreate(CropBase):
    pass

class CropUpdate(BaseModel):
    crop_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    season: Optional[str] = Field(default=None, min_length=1, max_length=50)
    water_requirement: Optional[float] = Field(default=None, gt=0)

    model_config = ConfigDict(str_strip_whitespace=True)

class CropResponse(CropBase):
    id: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)
