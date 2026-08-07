from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class AgroClimaticZone(Base):
    """
    ORM Model for Agro-Climatic Zones reference table.
    Stores zone codes (e.g. 'I-A', 'I-B', 'II-A'), names, and descriptions.
    """
    __tablename__ = "agro_climatic_zones"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    zone_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    zone_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
