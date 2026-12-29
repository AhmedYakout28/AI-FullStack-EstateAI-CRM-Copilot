from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base
from app.models.enums import FinishingStatus, PropertyAvailability, PropertyType, SellerType

if TYPE_CHECKING:
    from app.models.location import Location


class Property(Base):
    __tablename__ = "properties"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), nullable=False)
    location: Mapped["Location"] = relationship()  # noqa: F821

    property_type: Mapped[PropertyType] = mapped_column(
        String(30), nullable=False, default=PropertyType.APARTMENT.value
    )

    # --- التسعير (EGP فقط في هذا النطاق) ---
    price_egp: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="EGP")
    commission_percent: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False, default=2.5)

    # --- المساحة والمواصفات ---
    area_sqm: Mapped[int] = mapped_column(Integer, nullable=False)
    bedrooms: Mapped[int] = mapped_column(Integer, nullable=False)
    bathrooms: Mapped[int] = mapped_column(Integer, nullable=False)
    floor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_floors: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    building_age_years: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    finishing_status: Mapped[FinishingStatus] = mapped_column(
        String(30), nullable=False, default=FinishingStatus.LUX.value
    )
    has_elevator: Mapped[bool] = mapped_column(Boolean, default=False)
    is_furnished: Mapped[bool] = mapped_column(Boolean, default=False)
    has_sea_view: Mapped[bool] = mapped_column(Boolean, default=False)
    has_balcony: Mapped[bool] = mapped_column(Boolean, default=False)
    has_parking: Mapped[bool] = mapped_column(Boolean, default=False)

    availability: Mapped[PropertyAvailability] = mapped_column(
        String(30), nullable=False, default=PropertyAvailability.AVAILABLE.value
    )
    seller_type: Mapped[SellerType] = mapped_column(
        String(30), nullable=False, default=SellerType.OWNER.value
    )

    # صور توضيحية فقط (placeholders)، مش صور عقارات حقيقية
    photo_placeholder_seed: Mapped[str | None] = mapped_column(String(60), nullable=True)

    # --- علامات بيانات الديمو ---
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)
    demo_public_id: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Property {self.title} ({self.price_egp} EGP)>"
