from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from .groundwater import Groundwater
    from .weather import Weather
from sqlalchemy import String, Float, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class District(Base):
    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    district_name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    state: Mapped[str] = mapped_column(String(100), default="Rajasthan", nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    weather_records: Mapped[List["Weather"]] = relationship("Weather", back_populates="district", cascade="all, delete-orphan")
    groundwater_records: Mapped[List["Groundwater"]] = relationship("Groundwater", back_populates="district", cascade="all, delete-orphan")
