from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.database import Base

class AutomationRule(Base):
    __tablename__='automation_rules'
    id: Mapped[int]=mapped_column(primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey('organizations.id',ondelete='CASCADE'),nullable=False,index=True)
    name: Mapped[str]=mapped_column(String(180),nullable=False)
    trigger: Mapped[str]=mapped_column(String(80),nullable=False)
    conditions_json: Mapped[dict]=mapped_column(JSON,default=dict,nullable=False)
    actions_json: Mapped[list]=mapped_column(JSON,default=list,nullable=False)
    is_active: Mapped[bool]=mapped_column(Boolean,default=True,nullable=False)
    created_by_user_id: Mapped[int|None]=mapped_column(ForeignKey('users.id',ondelete='SET NULL'),nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),nullable=False)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now(),nullable=False)

class AutomationRun(Base):
    __tablename__='automation_runs'
    id: Mapped[int]=mapped_column(primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey('organizations.id',ondelete='CASCADE'),nullable=False,index=True)
    rule_id: Mapped[int]=mapped_column(ForeignKey('automation_rules.id',ondelete='CASCADE'),nullable=False,index=True)
    entity_type: Mapped[str|None]=mapped_column(String(50),nullable=True)
    entity_id: Mapped[int|None]=mapped_column(Integer,nullable=True)
    idempotency_key: Mapped[str]=mapped_column(String(160),nullable=False,index=True)
    status: Mapped[str]=mapped_column(String(30),default='completed',nullable=False)
    result_json: Mapped[dict|None]=mapped_column(JSON,nullable=True)
    error_message: Mapped[str|None]=mapped_column(Text,nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),server_default=func.now(),nullable=False)
