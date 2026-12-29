from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.database import Base

class OrganizationSettings(Base):
    __tablename__='organization_settings'
    organization_id: Mapped[int]=mapped_column(ForeignKey('organizations.id',ondelete='CASCADE'),primary_key=True)
    default_language: Mapped[str]=mapped_column(String(10),default='ar',nullable=False)
    currency: Mapped[str]=mapped_column(String(10),default='EGP',nullable=False)
    timezone: Mapped[str]=mapped_column(String(60),default='Africa/Cairo',nullable=False)
    logo_url: Mapped[str|None]=mapped_column(String(500),nullable=True)
    plan: Mapped[str]=mapped_column(String(30),default='trial',nullable=False)
    trial_ends_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    features_json: Mapped[dict]=mapped_column(JSON,default=dict,nullable=False)
    limits_json: Mapped[dict]=mapped_column(JSON,default=dict,nullable=False)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now(),nullable=False)
