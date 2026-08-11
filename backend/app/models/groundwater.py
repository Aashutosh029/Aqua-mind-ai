from datetime import datetime, date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .district import District
from sqlalchemy import String, Float, DateTime, Date, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class Groundwater(Base):
    __tablename__ = "groundwater"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), nullable=False)
    measurement_date: Mapped[date] = mapped_column(Date, nullable=False)
    water_level: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)

    # Relationships
    district: Mapped["District"] = relationship("District", back_populates="groundwater_records")
