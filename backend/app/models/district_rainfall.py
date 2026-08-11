from datetime import datetime
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from .district import District
from sqlalchemy import String, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class DistrictRainfallBaseline(Base):
    """
    ORM Model for District Seasonal Rainfall Baselines.
    Stores historical monsoonal/seasonal rainfall baselines per district (in mm).
    """
    __tablename__ = "district_rainfall_baselines"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), nullable=False, index=True)
    season: Mapped[str] = mapped_column(String(50), default="Kharif", nullable=False)
    baseline_rainfall_mm: Mapped[float] = mapped_column(Float, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    district: Mapped["District"] = relationship("District", backref="rainfall_baselines")
