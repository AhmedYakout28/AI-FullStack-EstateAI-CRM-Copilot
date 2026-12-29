from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class AgentOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    hire_date: date | None
    is_active: bool
    demo_public_id: str | None

    model_config = ConfigDict(from_attributes=True)


class AgentCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=160)
    phone: str = Field(min_length=7, max_length=40)
    hire_date: date | None = None


class AgentUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, min_length=5, max_length=160)
    phone: str | None = Field(default=None, min_length=7, max_length=40)
    hire_date: date | None = None
    is_active: bool | None = None
