from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import FinishingStatus, PropertyAvailability, PropertyType, SellerType
from app.schemas.location import LocationOut


class PropertyBase(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    location_id: int
    property_type: PropertyType = PropertyType.APARTMENT
    price_egp: int = Field(gt=0)
    commission_percent: float = Field(default=2.5, ge=0, le=10)
    area_sqm: int = Field(gt=0)
    bedrooms: int = Field(ge=0, le=15)
    bathrooms: int = Field(ge=0, le=15)
    floor: int = Field(default=0, ge=0)
    total_floors: int = Field(default=1, ge=1)
    building_age_years: int = Field(default=0, ge=0, le=100)
    finishing_status: FinishingStatus = FinishingStatus.LUX
    has_elevator: bool = False
    is_furnished: bool = False
    has_sea_view: bool = False
    has_balcony: bool = False
    has_parking: bool = False
    availability: PropertyAvailability = PropertyAvailability.AVAILABLE
    seller_type: SellerType = SellerType.OWNER


class PropertyCreate(PropertyBase):
    @model_validator(mode="after")
    def _floor_within_building(self) -> PropertyCreate:
        if self.floor > self.total_floors:
            raise ValueError("floor cannot be greater than total_floors")
        return self


class PropertyUpdate(BaseModel):
    """كل الحقول اختيارية — تحديث جزئي (PATCH)."""

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    location_id: int | None = None
    property_type: PropertyType | None = None
    price_egp: int | None = Field(default=None, gt=0)
    commission_percent: float | None = Field(default=None, ge=0, le=10)
    area_sqm: int | None = Field(default=None, gt=0)
    bedrooms: int | None = Field(default=None, ge=0, le=15)
    bathrooms: int | None = Field(default=None, ge=0, le=15)
    floor: int | None = Field(default=None, ge=0)
    total_floors: int | None = Field(default=None, ge=1)
    building_age_years: int | None = Field(default=None, ge=0, le=100)
    finishing_status: FinishingStatus | None = None
    has_elevator: bool | None = None
    is_furnished: bool | None = None
    has_sea_view: bool | None = None
    has_balcony: bool | None = None
    has_parking: bool | None = None
    availability: PropertyAvailability | None = None
    seller_type: SellerType | None = None


class PropertyOut(PropertyBase):
    id: int
    is_demo: bool
    demo_public_id: str | None
    currency: str
    location: LocationOut
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
