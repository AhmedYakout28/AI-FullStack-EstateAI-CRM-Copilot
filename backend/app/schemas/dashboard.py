from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class StatCards(BaseModel):
    total_leads: int
    hot_leads: int
    active_properties: int
    viewings_this_week: int
    total_deals: int
    conversion_rate_percent: float
    overdue_followups: int


class LeadStatusBucket(BaseModel):
    status: str
    count: int


class LocationBucket(BaseModel):
    location_name_ar: str
    location_name_en: str
    count: int


class BudgetBucket(BaseModel):
    label: str
    count: int


class AgentLeaderboardRow(BaseModel):
    agent_id: int
    full_name: str
    won_deals: int
    conversion_rate_percent: float


class RecentActivityRow(BaseModel):
    id: int
    lead_id: int
    lead_name: str
    activity_type: str
    summary: str
    occurred_at: datetime


class DashboardSummary(BaseModel):
    stats: StatCards
    lead_distribution_by_status: list[LeadStatusBucket]
    property_distribution_by_location: list[LocationBucket]
    budget_distribution: list[BudgetBucket]
    top_agents: list[AgentLeaderboardRow]
    recent_activities: list[RecentActivityRow]
