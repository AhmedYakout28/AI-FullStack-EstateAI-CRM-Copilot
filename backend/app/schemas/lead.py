from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import (
    LeadSource,
    LeadStatus,
    LeadTemperature,
    PropertyType,
    PurchasePurpose,
)


class LeadBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str | None = None
    phone: str = Field(min_length=5, max_length=40)
    source: LeadSource
    budget_min_egp: int = Field(gt=0)
    budget_max_egp: int = Field(gt=0)
    preferred_location_ids: list[int] = Field(default_factory=list)
    preferred_property_type: PropertyType | None = None
    preferred_bedrooms: int | None = Field(default=None, ge=0, le=15)
    purpose: PurchasePurpose = PurchasePurpose.LIVING
    purchase_timeline_days: int = Field(default=90, gt=0)
    assigned_agent_id: int | None = None
    requires_elevator: bool = False
    requires_furnished: bool = False
    requires_sea_view: bool = False


class LeadCreate(LeadBase):
    @model_validator(mode="after")
    def _budget_range_valid(self) -> LeadCreate:
        if self.budget_min_egp > self.budget_max_egp:
            raise ValueError("budget_min_egp cannot be greater than budget_max_egp")
        return self


class LeadUpdate(BaseModel):
    """تحديث جزئي — يُستخدم غالبًا لتغيير الحالة أو الوكيل المسؤول أو المتابعة القادمة."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = None
    phone: str | None = Field(default=None, min_length=5, max_length=40)
    status: LeadStatus | None = None
    assigned_agent_id: int | None = None
    budget_min_egp: int | None = Field(default=None, gt=0)
    budget_max_egp: int | None = Field(default=None, gt=0)
    next_follow_up_at: datetime | None = None
    last_contact_at: datetime | None = None
    requires_elevator: bool | None = None
    requires_furnished: bool | None = None
    requires_sea_view: bool | None = None


class LeadOut(LeadBase):
    id: int
    status: LeadStatus
    lead_score: int
    lead_temperature: LeadTemperature
    last_contact_at: datetime | None
    next_follow_up_at: datetime | None
    is_demo: bool
    demo_public_id: str | None
    demo_persona: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
