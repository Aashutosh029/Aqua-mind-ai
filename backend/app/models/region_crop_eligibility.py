from datetime import datetime
from sqlalchemy import String, DateTime, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class RegionCropEligibility(Base):
    """
    ORM Model for State/Region Crop Eligibility Mappings.
    Defines which crop classes are agronomically viable for specific geographical regions.
    """
    __tablename__ = "region_crop_eligibility"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    region_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("region_name", "crop_name", name="uq_region_crop"),
    )
