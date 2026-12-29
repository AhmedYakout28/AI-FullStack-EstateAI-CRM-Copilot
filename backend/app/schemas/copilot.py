from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CopilotQueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    agent_id: int | None = None
    lead_id: int | None = Field(
        default=None, description="لو السؤال عن عميل معيّن ومفيش رقمه واضح في النص"
    )


class CopilotQueryResponse(BaseModel):
    tool_used: str | None
    structured_result: dict[str, Any]
    explanation: str
    ai_enabled: bool
    latency_ms: int
