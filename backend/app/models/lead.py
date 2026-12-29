from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    ARRAY,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base
from app.models.enums import (
    ActivityType,
    LeadSource,
    LeadStatus,
    LeadTemperature,
    PropertyType,
    PurchasePurpose,
)

if TYPE_CHECKING:
    from app.models.agent import Agent


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # إيميل ديمو آمن فقط، بنمط demo.<name><n>@example.com — يُفرض في طبقة توليد البيانات
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    # رقم هاتف وهمي واضح الشكل (مش رقم حقيقي محتمل) — يُفرض في طبقة توليد البيانات أيضًا
    phone: Mapped[str] = mapped_column(String(40), nullable=False)

    source: Mapped[LeadSource] = mapped_column(String(30), nullable=False)

    budget_min_egp: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_max_egp: Mapped[int] = mapped_column(Integer, nullable=False)

    preferred_location_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer), default=list)
    preferred_property_type: Mapped[PropertyType | None] = mapped_column(String(30), nullable=True)
    preferred_bedrooms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    purpose: Mapped[PurchasePurpose] = mapped_column(
        String(20), nullable=False, default=PurchasePurpose.LIVING.value
    )
    purchase_timeline_days: Mapped[int] = mapped_column(
        Integer, nullable=False, default=90
    )  # عدد الأيام المتوقعة لاتخاذ القرار

    status: Mapped[LeadStatus] = mapped_column(
        String(30), nullable=False, default=LeadStatus.NEW.value
    )
    lead_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 0-100 حتمي
    lead_temperature: Mapped[LeadTemperature] = mapped_column(
        String(10), nullable=False, default=LeadTemperature.COLD.value
    )

    assigned_agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    assigned_agent: Mapped["Agent | None"] = relationship()  # noqa: F821

    requires_elevator: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_furnished: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_sea_view: Mapped[bool] = mapped_column(Boolean, default=False)

    last_contact_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_follow_up_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)
    demo_public_id: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)
    demo_persona: Mapped[str | None] = mapped_column(String(60), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    activities: Mapped[list["LeadActivity"]] = relationship(
        back_populates="lead", cascade="all, delete-orphan"
    )
    notes: Mapped[list["LeadNote"]] = relationship(
        back_populates="lead", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Lead {self.name} ({self.status})>"


class LeadActivity(Base):
    """
    سجل نشاط موحّد لكل تفاعل مع العميل (مكالمة، رسالة، معاينة مجدولة، تغيير حالة...).
    هذا الجدول هو أساس ربط: Lead → Activities → Viewings/Calls/Messages المطلوب في المواصفة.
    """

    __tablename__ = "lead_activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    property_id: Mapped[int | None] = mapped_column(
        ForeignKey("properties.id", ondelete="SET NULL"), nullable=True
    )

    activity_type: Mapped[ActivityType] = mapped_column(String(30), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)

    lead: Mapped["Lead"] = relationship(back_populates="activities")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LeadActivity {self.activity_type} lead={self.lead_id}>"


class LeadNote(Base):
    __tablename__ = "lead_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)

    lead: Mapped["Lead"] = relationship(back_populates="notes")
