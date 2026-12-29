from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import DealStage


class DealOut(BaseModel):
    id: int
    lead_id: int
    property_id: int
    agent_id: int
    stage: DealStage
    agreed_price_egp: int | None
    commission_egp: int | None
    lost_reason: str | None
    created_at: datetime
    closed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class PipelineStageSummary(BaseModel):
    stage: str
    leads_count: int
    deals_count: int
    total_agreed_value_egp: int


class PipelineSummary(BaseModel):
    stages: list[PipelineStageSummary]
    total_leads: int
    total_deals: int
    total_closed_won_value_egp: int
