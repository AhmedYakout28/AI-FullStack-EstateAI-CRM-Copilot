"""
الأدوات (Tools) العشرة اللي الـ AI Copilot مسموحله يستخدمها، زي ما في المواصفة الأصلية
بالظبط: search_properties, get_property, search_leads, get_lead, get_hot_leads,
get_overdue_followups, get_client_requirements, match_properties_to_client,
get_sales_pipeline, get_agent_performance.

قاعدة صارمة: كل دالة هنا بترجّع بيانات حقيقية من PostgreSQL فقط (SQLAlchemy)، مفيش
أي استدعاء لذكاء اصطناعي جوّه الملف ده. الـ LLM بياخد الـ dict الراجع من هنا ويشرحه
بس — مينفعش يخترع نتيجة مش راجعة من هنا.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.agent import Agent
from app.models.deal import Deal
from app.models.enums import DealStage, LeadStatus, LeadTemperature, PropertyAvailability
from app.models.lead import Lead
from app.models.location import Location
from app.models.property import Property
from app.models.task import Task
from app.services.lead_scoring import score_lead
from app.services.property_matching import match_properties


def _property_to_dict(prop: Property) -> dict[str, Any]:
    return {
        "id": prop.id,
        "demo_public_id": prop.demo_public_id,
        "title": prop.title,
        "location": prop.location.name_ar if prop.location else None,
        "price_egp": prop.price_egp,
        "area_sqm": prop.area_sqm,
        "bedrooms": prop.bedrooms,
        "bathrooms": prop.bathrooms,
        "has_sea_view": prop.has_sea_view,
        "has_elevator": prop.has_elevator,
        "is_furnished": prop.is_furnished,
        "availability": prop.availability,
    }


def _lead_to_dict(lead: Lead) -> dict[str, Any]:
    return {
        "id": lead.id,
        "demo_public_id": lead.demo_public_id,
        "name": lead.name,
        "phone": lead.phone,
        "status": lead.status,
        "lead_score": lead.lead_score,
        "lead_temperature": lead.lead_temperature,
        "budget_min_egp": lead.budget_min_egp,
        "budget_max_egp": lead.budget_max_egp,
        "assigned_agent_id": lead.assigned_agent_id,
        "next_follow_up_at": lead.next_follow_up_at.isoformat() if lead.next_follow_up_at else None,
    }


def search_properties(
    db: Session,
    *,
    organization_id: int,
    location_name: str | None = None,
    max_price: int | None = None,
    min_price: int | None = None,
    bedrooms: int | None = None,
    has_sea_view: bool | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    stmt = select(Property).options(joinedload(Property.location)).where(Property.organization_id == organization_id)
    stmt = stmt.where(Property.organization_id == organization_id, Property.availability == PropertyAvailability.AVAILABLE.value)

    if location_name:
        stmt = stmt.join(Location).where(
            Location.name_ar.ilike(f"%{location_name}%")
            | Location.name_en.ilike(f"%{location_name}%")
        )
    if max_price is not None:
        stmt = stmt.where(Property.price_egp <= max_price)
    if min_price is not None:
        stmt = stmt.where(Property.price_egp >= min_price)
    if bedrooms is not None:
        stmt = stmt.where(Property.bedrooms == bedrooms)
    if has_sea_view:
        stmt = stmt.where(Property.has_sea_view.is_(True))

    stmt = stmt.order_by(Property.price_egp.asc()).limit(limit)
    results = db.scalars(stmt).unique().all()

    return {
        "tool": "search_properties",
        "count": len(results),
        "properties": [_property_to_dict(p) for p in results],
    }


def get_property(db: Session, property_id: int, *, organization_id: int) -> dict[str, Any]:
    prop = db.scalar(select(Property).where(Property.id == property_id, Property.organization_id == organization_id))
    if prop is None:
        return {"tool": "get_property", "found": False}
    return {"tool": "get_property", "found": True, "property": _property_to_dict(prop)}


def search_leads(
    db: Session,
    *,
    organization_id: int,
    status: str | None = None,
    temperature: str | None = None,
    name_search: str | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    stmt = select(Lead).where(Lead.organization_id == organization_id)
    if status:
        stmt = stmt.where(Lead.status == status)
    if temperature:
        stmt = stmt.where(Lead.lead_temperature == temperature)
    if name_search:
        stmt = stmt.where(Lead.name.ilike(f"%{name_search}%"))
    stmt = stmt.order_by(Lead.updated_at.desc()).limit(limit)
    results = db.scalars(stmt).all()

    return {
        "tool": "search_leads",
        "count": len(results),
        "leads": [_lead_to_dict(lead) for lead in results],
    }


def get_lead(db: Session, lead_id: int, *, organization_id: int) -> dict[str, Any]:
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == organization_id))
    if lead is None:
        return {"tool": "get_lead", "found": False}

    score_result = score_lead(
        status=LeadStatus(lead.status),
        purchase_timeline_days=lead.purchase_timeline_days,
        now=datetime.now(UTC),
        last_contact_at=lead.last_contact_at,
        next_follow_up_at=lead.next_follow_up_at,
    )

    return {
        "tool": "get_lead",
        "found": True,
        "lead": _lead_to_dict(lead),
        "score_explanation": {
            "score": score_result.score,
            "temperature": score_result.temperature.value,
            "reasons": score_result.reasons,
            "recommended_next_action": score_result.recommended_next_action,
        },
    }


def get_hot_leads(db: Session, *, organization_id: int, limit: int = 10) -> dict[str, Any]:
    stmt = (
        select(Lead)
        .where(Lead.organization_id == organization_id, Lead.lead_temperature == LeadTemperature.HOT.value)
        .order_by(Lead.lead_score.desc())
        .limit(limit)
    )
    results = db.scalars(stmt).all()
    return {
        "tool": "get_hot_leads",
        "count": len(results),
        "leads": [_lead_to_dict(lead) for lead in results],
    }


def get_overdue_followups(db: Session, *, organization_id: int, limit: int = 10) -> dict[str, Any]:
    now = datetime.now(UTC)
    stmt = (
        select(Task)
        .options(joinedload(Task.lead), joinedload(Task.agent))
        .where(Task.organization_id == organization_id, Task.due_at < now, Task.status.in_(["pending", "overdue"]))
        .order_by(Task.due_at.asc())
        .limit(limit)
    )
    results = db.scalars(stmt).unique().all()
    return {
        "tool": "get_overdue_followups",
        "count": len(results),
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "due_at": t.due_at.isoformat(),
                "lead_name": t.lead.name if t.lead else None,
                "agent_name": t.agent.full_name if t.agent else None,
                "days_overdue": (now - t.due_at).days,
            }
            for t in results
        ],
    }


def get_client_requirements(db: Session, lead_id: int, *, organization_id: int) -> dict[str, Any]:
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == organization_id))
    if lead is None:
        return {"tool": "get_client_requirements", "found": False}

    preferred_locations = []
    if lead.preferred_location_ids:
        locs = db.scalars(
            select(Location).where(Location.id.in_(lead.preferred_location_ids))
        ).all()
        preferred_locations = [loc.name_ar for loc in locs]

    return {
        "tool": "get_client_requirements",
        "found": True,
        "requirements": {
            "budget_min_egp": lead.budget_min_egp,
            "budget_max_egp": lead.budget_max_egp,
            "purpose": lead.purpose,
            "preferred_property_type": lead.preferred_property_type,
            "preferred_bedrooms": lead.preferred_bedrooms,
            "preferred_locations": preferred_locations,
            "requires_elevator": lead.requires_elevator,
            "requires_furnished": lead.requires_furnished,
            "requires_sea_view": lead.requires_sea_view,
        },
    }


def match_properties_to_client(db: Session, lead_id: int, *, organization_id: int, limit: int = 5) -> dict[str, Any]:
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == organization_id))
    if lead is None:
        return {"tool": "match_properties_to_client", "found": False}

    candidate_properties = (
        db.scalars(
            select(Property)
            .options(joinedload(Property.location))
            .where(Property.availability == PropertyAvailability.AVAILABLE.value)
        )
        .unique()
        .all()
    )

    matches = match_properties(lead, list(candidate_properties), limit=limit)

    return {
        "tool": "match_properties_to_client",
        "found": True,
        "lead_name": lead.name,
        "matches": [
            {
                "property": _property_to_dict(m.property),
                "match_score": m.score,
                "reasons": m.reasons,
            }
            for m in matches
        ],
    }


def get_sales_pipeline(db: Session, *, organization_id: int) -> dict[str, Any]:
    rows = db.execute(select(Lead.status, Lead.id).where(Lead.organization_id == organization_id)).all()
    counts: dict[str, int] = {}
    for status, _ in rows:
        counts[status] = counts.get(status, 0) + 1

    ordered = [s.value for s in LeadStatus]
    return {
        "tool": "get_sales_pipeline",
        "stages": [{"stage": s, "leads_count": counts.get(s, 0)} for s in ordered],
        "total_leads": len(rows),
    }


def get_agent_performance(
    db: Session, *, organization_id: int, agent_id: int | None = None, limit: int = 10
) -> dict[str, Any]:
    from sqlalchemy import case, func

    won = case((Deal.stage == DealStage.CLOSED_WON.value, 1), else_=0)
    lost = case((Deal.stage == DealStage.CLOSED_LOST.value, 1), else_=0)

    stmt = (
        select(
            Agent.id,
            Agent.full_name,
            func.coalesce(func.sum(won), 0),
            func.coalesce(func.sum(lost), 0),
        )
        .join(Deal, Deal.agent_id == Agent.id)
        .where(Agent.organization_id == organization_id, Deal.organization_id == organization_id)
        .group_by(Agent.id, Agent.full_name)
    )
    if agent_id is not None:
        stmt = stmt.where(Agent.id == agent_id)
    stmt = stmt.order_by(func.coalesce(func.sum(won), 0).desc()).limit(limit)

    rows = db.execute(stmt).all()
    agents = []
    for aid, name, won_count, lost_count in rows:
        closed = won_count + lost_count
        rate = round((won_count / closed) * 100, 1) if closed else 0.0
        agents.append(
            {
                "agent_id": aid,
                "full_name": name,
                "won_deals": won_count,
                "lost_deals": lost_count,
                "conversion_rate_percent": rate,
            }
        )

    return {"tool": "get_agent_performance", "agents": agents}



def search_knowledge(db: Session, *, organization_id: int, query: str, limit: int = 5) -> dict[str, Any]:
    from app.services.rag import retrieve
    results = retrieve(db, organization_id=organization_id, query=query, limit=limit)
    return {
        "tool": "search_knowledge",
        "count": len(results),
        "results": [
            {"document_id": r.document_id, "title": r.document_title, "filename": r.filename,
             "category": r.category, "chunk_index": r.chunk_index, "score": round(r.score, 3),
             "content": r.content[:1800]} for r in results
        ],
    }

# اسم كل أداة → الدالة المنفّذة، تُستخدم من copilot.py لاستدعاء الأداة اللي الـ intent
# detection قرر إنها الأنسب لسؤال المستخدم.
ToolFunction = Callable[..., dict[str, Any]]

TOOL_REGISTRY: dict[str, ToolFunction] = {
    "search_properties": search_properties,
    "get_property": get_property,
    "search_leads": search_leads,
    "get_lead": get_lead,
    "get_hot_leads": get_hot_leads,
    "get_overdue_followups": get_overdue_followups,
    "get_client_requirements": get_client_requirements,
    "match_properties_to_client": match_properties_to_client,
    "get_sales_pipeline": get_sales_pipeline,
    "get_agent_performance": get_agent_performance,
    "search_knowledge": search_knowledge,
}
