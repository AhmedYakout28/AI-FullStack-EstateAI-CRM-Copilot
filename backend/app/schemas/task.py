from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TaskStatus, TaskType


class TaskBase(BaseModel):
    lead_id: int
    agent_id: int
    task_type: TaskType
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    due_at: datetime


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    """يُستخدم غالبًا لتعليم المهمة كمنجزة أو تأجيلها."""

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    due_at: datetime | None = None
    status: TaskStatus | None = None


class TaskOut(TaskBase):
    id: int
    status: TaskStatus
    completed_at: datetime | None
    is_demo: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
