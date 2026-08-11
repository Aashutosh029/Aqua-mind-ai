from datetime import datetime, date
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from .district import District
from sqlalchemy import Float, DateTime, Date, ForeignKey, func, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Weather(Base):
    __tablename__ = "weather"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), nullable=False)

    date: Mapped[date] = mapped_column(Date, nullable=False)

    temperature: Mapped[float] = mapped_column(Float, nullable=False)
    feels_like: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    humidity: Mapped[float] = mapped_column(Float, nullable=False)
    pressure: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rainfall: Mapped[float] = mapped_column(Float, nullable=False)
    wind_speed: Mapped[float] = mapped_column(Float, nullable=False)
    wind_unit: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    visibility: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cloud_cover: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    weather_main: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    weather_description: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    icon: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    district: Mapped["District"] = relationship(
        "District",
        back_populates="weather_records"
    )