from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.models.agent import Agent
from app.models.deal import Deal
from app.models.enums import (
    DealStage,
    LeadStatus,
    LeadTemperature,
    PropertyAvailability,
    TaskStatus,
)
from app.models.lead import Lead, LeadActivity
from app.models.location import Location
from app.models.property import Property
from app.models.task import Task
from app.models.viewing import Viewing
from app.schemas.dashboard import (
    AgentLeaderboardRow,
    BudgetBucket,
    DashboardSummary,
    LeadStatusBucket,
    LocationBucket,
    RecentActivityRow,
    StatCards,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# حدود شرائح الميزانية (EGP) — لتوزيع تقريبي مفهوم لفريق المبيعات
_BUDGET_BUCKETS: list[tuple[str, int, int | None]] = [
    ("أقل من 2 مليون", 0, 2_000_000),
    ("2 - 4 مليون", 2_000_000, 4_000_000),
    ("4 - 7 مليون", 4_000_000, 7_000_000),
    ("7 مليون فأكثر", 7_000_000, None),
]


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> DashboardSummary:
    now = datetime.utcnow()
    week_start = (now - timedelta(days=now.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    week_end = week_start + timedelta(days=7)

    stats = _build_stats(db, now, week_start, week_end, user.organization_id)
    lead_distribution = _lead_distribution_by_status(db, user.organization_id)
    property_distribution = _property_distribution_by_location(db, user.organization_id)
    budget_distribution = _budget_distribution(db, user.organization_id)
    top_agents = _top_agents(db, user.organization_id)
    recent_activities = _recent_activities(db, user.organization_id)

    return DashboardSummary(
        stats=stats,
        lead_distribution_by_status=lead_distribution,
        property_distribution_by_location=property_distribution,
        budget_distribution=budget_distribution,
        top_agents=top_agents,
        recent_activities=recent_activities,
    )


def _build_stats(db: Session, now: datetime, week_start: datetime, week_end: datetime, org_id: int) -> StatCards:
    total_leads = db.scalar(select(func.count()).select_from(Lead).where(Lead.organization_id == org_id)) or 0
    hot_leads = (
        db.scalar(
            select(func.count())
            .select_from(Lead)
            .where(Lead.lead_temperature == LeadTemperature.HOT.value)
        )
        or 0
    )
    active_properties = (
        db.scalar(
            select(func.count())
            .select_from(Property)
            .where(Property.availability == PropertyAvailability.AVAILABLE.value)
        )
        or 0
    )
    viewings_this_week = (
        db.scalar(
            select(func.count())
            .select_from(Viewing)
            .where(Viewing.scheduled_at >= week_start, Viewing.scheduled_at < week_end)
        )
        or 0
    )
    total_deals = db.scalar(select(func.count()).select_from(Deal).where(Deal.organization_id == org_id)) or 0

    won = case((Deal.stage == DealStage.CLOSED_WON.value, 1), else_=0)
    lost = case((Deal.stage == DealStage.CLOSED_LOST.value, 1), else_=0)
    won_count, lost_count = db.execute(
        select(func.coalesce(func.sum(won), 0), func.coalesce(func.sum(lost), 0))
        .where(Deal.organization_id == org_id)
    ).one()
    closed = won_count + lost_count
    conversion_rate = round((won_count / closed) * 100, 1) if closed else 0.0

    overdue_followups = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(
                Task.organization_id == org_id,
                Task.due_at < now,
                Task.status.in_([TaskStatus.PENDING.value, TaskStatus.OVERDUE.value]),
            )
        )
        or 0
    )

    return StatCards(
        total_leads=total_leads,
        hot_leads=hot_leads,
        active_properties=active_properties,
        viewings_this_week=viewings_this_week,
        total_deals=total_deals,
        conversion_rate_percent=conversion_rate,
        overdue_followups=overdue_followups,
    )


def _lead_distribution_by_status(db: Session, org_id: int) -> list[LeadStatusBucket]:
    rows = db.execute(select(Lead.status, func.count()).where(Lead.organization_id == org_id).group_by(Lead.status)).all()
    counts = {status: count for status, count in rows}
    # نفس ترتيب مراحل الـ pipeline دائمًا، حتى لو مرحلة معينة عدد عملائها صفر
    ordered_statuses = [s.value for s in LeadStatus]
    return [
        LeadStatusBucket(status=status, count=counts.get(status, 0)) for status in ordered_statuses
    ]


def _property_distribution_by_location(db: Session, org_id: int) -> list[LocationBucket]:
    rows = db.execute(
        select(Location.name_ar, Location.name_en, func.count(Property.id))
        .join(Property, Property.location_id == Location.id)
        .where(Location.level == "neighborhood", Property.organization_id == org_id)
        .group_by(Location.id, Location.name_ar, Location.name_en)
        .order_by(func.count(Property.id).desc())
    ).all()
    return [
        LocationBucket(location_name_ar=ar, location_name_en=en, count=count)
        for ar, en, count in rows
    ]


def _budget_distribution(db: Session, org_id: int) -> list[BudgetBucket]:
    # نستخدم متوسط (budget_min, budget_max) كنقطة تمثيلية لكل عميل
    midpoint = (Lead.budget_min_egp + Lead.budget_max_egp) / 2
    buckets: list[BudgetBucket] = []
    for label, low, high in _BUDGET_BUCKETS:
        stmt = select(func.count()).select_from(Lead).where(Lead.organization_id == org_id, midpoint >= low)
        if high is not None:
            stmt = stmt.where(midpoint < high)
        buckets.append(BudgetBucket(label=label, count=db.scalar(stmt) or 0))
    return buckets


def _top_agents(db: Session, org_id: int, limit: int = 5) -> list[AgentLeaderboardRow]:
    won = case((Deal.stage == DealStage.CLOSED_WON.value, 1), else_=0)
    lost = case((Deal.stage == DealStage.CLOSED_LOST.value, 1), else_=0)

    rows = db.execute(
        select(
            Agent.id,
            Agent.full_name,
            func.coalesce(func.sum(won), 0).label("won_count"),
            func.coalesce(func.sum(lost), 0).label("lost_count"),
        )
        .join(Deal, Deal.agent_id == Agent.id)
        .where(Agent.organization_id == org_id, Deal.organization_id == org_id)
        .group_by(Agent.id, Agent.full_name)
        .order_by(func.coalesce(func.sum(won), 0).desc())
        .limit(limit)
    ).all()

    result: list[AgentLeaderboardRow] = []
    for agent_id, full_name, won_count, lost_count in rows:
        closed = won_count + lost_count
        rate = round((won_count / closed) * 100, 1) if closed else 0.0
        result.append(
            AgentLeaderboardRow(
                agent_id=agent_id,
                full_name=full_name,
                won_deals=won_count,
                conversion_rate_percent=rate,
            )
        )
    return result


def _recent_activities(db: Session, org_id: int, limit: int = 10) -> list[RecentActivityRow]:
    rows = db.execute(
        select(LeadActivity, Lead.name)
        .join(Lead, Lead.id == LeadActivity.lead_id)
        .where(LeadActivity.organization_id == org_id, Lead.organization_id == org_id)
        .order_by(LeadActivity.occurred_at.desc())
        .limit(limit)
    ).all()
    return [
        RecentActivityRow(
            id=activity.id,
            lead_id=activity.lead_id,
            lead_name=lead_name,
            activity_type=activity.activity_type,
            summary=activity.summary,
            occurred_at=activity.occurred_at,
        )
        for activity, lead_name in rows
    ]
