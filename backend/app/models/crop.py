from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    crop_name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    season: Mapped[str] = mapped_column(String(50), nullable=False)
    water_requirement: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Agronomic Profile Parameters
    optimal_temperature: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    optimal_humidity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    optimal_ph: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    nitrogen_requirement: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    phosphorus_requirement: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    potassium_requirement: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

