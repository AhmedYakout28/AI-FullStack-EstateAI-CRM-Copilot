from __future__ import annotations

from pydantic import BaseModel


class CountItem(BaseModel):
    label: str
    count: int


class PriceRangeBucket(BaseModel):
    label: str
    properties_count: int


class AnalyticsBreakdown(BaseModel):
    lead_source_breakdown: list[CountItem]
    activity_type_breakdown: list[CountItem]
    price_range_distribution: list[PriceRangeBucket]
