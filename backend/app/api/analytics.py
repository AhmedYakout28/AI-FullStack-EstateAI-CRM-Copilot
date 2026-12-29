from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.services.entitlements import require_feature
from app.models.lead import Lead, LeadActivity
from app.models.property import Property
from app.schemas.analytics import AnalyticsBreakdown, CountItem, PriceRangeBucket

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

_PRICE_BUCKETS = [
    (0, 2_000_000, "أقل من 2 مليون"),
    (2_000_000, 4_000_000, "2 - 4 مليون"),
    (4_000_000, 7_000_000, "4 - 7 مليون"),
    (7_000_000, 12_000_000, "7 - 12 مليون"),
    (12_000_000, None, "أكتر من 12 مليون"),
]


@router.get("/breakdown", response_model=AnalyticsBreakdown)
def get_analytics_breakdown(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> AnalyticsBreakdown:
    require_feature(db, user.organization_id, "advanced_analytics")
    source_rows = db.execute(select(Lead.source, func.count()).where(Lead.organization_id == user.organization_id).group_by(Lead.source)).all()
    lead_source_breakdown = [
        CountItem(label=str(source), count=count) for source, count in source_rows
    ]

    activity_rows = db.execute(
        select(LeadActivity.activity_type, func.count()).where(LeadActivity.organization_id == user.organization_id).group_by(LeadActivity.activity_type)
    ).all()
    activity_type_breakdown = [
        CountItem(label=str(activity_type), count=count) for activity_type, count in activity_rows
    ]

    price_range_distribution: list[PriceRangeBucket] = []
    for low, high, label in _PRICE_BUCKETS:
        stmt = select(func.count()).select_from(Property).where(Property.organization_id == user.organization_id, Property.price_egp >= low)
        if high is not None:
            stmt = stmt.where(Property.price_egp < high)
        count = db.scalar(stmt) or 0
        price_range_distribution.append(PriceRangeBucket(label=label, properties_count=count))

    return AnalyticsBreakdown(
        lead_source_breakdown=lead_source_breakdown,
        activity_type_breakdown=activity_type_breakdown,
        price_range_distribution=price_range_distribution,
    )
