from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import MessageSender


class ConversationMessageOut(BaseModel):
    id: int
    sender: MessageSender
    content: str
    sent_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationSummaryOut(BaseModel):
    id: int
    lead_id: int
    lead_name: str
    agent_id: int | None
    agent_name: str | None
    channel: str
    message_count: int
    last_message_at: datetime
    last_message_preview: str
    created_at: datetime


class ConversationDetailOut(BaseModel):
    id: int
    lead_id: int
    lead_name: str
    lead_phone: str
    agent_id: int | None
    agent_name: str | None
    channel: str
    created_at: datetime
    messages: list[ConversationMessageOut]
