"""
الـ 8 سيناريوهات الجاهزة من مواصفة الديمو الأصلية. كل سيناريو دالة واحدة بترجّع
بيانات حقيقية من قاعدة البيانات (SQL حتمي بالكامل، صفر ذكاء اصطناعي) — تُستخدم من
لوحة الـ Demo Mode في الواجهة (زر "Load Scenario") ومن أي اختبار.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.ai.tools import (
    get_agent_performance,
    get_hot_leads,
    get_overdue_followups,
    search_properties,
)
from app.ai.tools import match_properties_to_client as _match_properties_to_client
from app.models.deal import Deal
from app.models.enums import DealStage, LeadStatus
from app.models.lead import Lead
from app.models.viewing import Viewing


def scenario_hot_leads_today(db: Session) -> dict[str, Any]:
    return get_hot_leads(db, limit=20)


def scenario_smouha_3br_under_5m(db: Session) -> dict[str, Any]:
    """عملاء عايزين شقق 3 غرف في سموحة تحت 5 مليون — مثال المواصفة الأصلية بالحرف."""
    return search_properties(db, location_name="سموحة", bedrooms=3, max_price=5_000_000, limit=20)


def scenario_overdue_followups(db: Session) -> dict[str, Any]:
    return get_overdue_followups(db, limit=20)


def scenario_rejected_due_to_price(db: Session) -> dict[str, Any]:
    """عملاء رفضوا عقار بسبب السعر (صفقات closed_lost وسبب الرفض فيه كلمة 'سعر')."""
    stmt = (
        select(Deal)
        .options(joinedload(Deal.lead), joinedload(Deal.property))
        .where(Deal.stage == DealStage.CLOSED_LOST.value, Deal.lost_reason.ilike("%سعر%"))
        .order_by(Deal.updated_at.desc())
        .limit(20)
    )
    deals = db.scalars(stmt).unique().all()
    return {
        "tool": "scenario_rejected_due_to_price",
        "count": len(deals),
        "deals": [
            {
                "lead_name": d.lead.name if d.lead else None,
                "property_title": d.property.title if d.property else None,
                "lost_reason": d.lost_reason,
            }
            for d in deals
        ],
    }


def scenario_viewed_not_negotiated(db: Session) -> dict[str, Any]:
    """عملاء عاينوا عقار لكن لسه ما دخلوش مرحلة تفاوض (ولا اتقفلت الصفقة)."""
    pre_negotiation_statuses = [
        LeadStatus.NEW.value,
        LeadStatus.CONTACTED.value,
        LeadStatus.QUALIFIED.value,
        LeadStatus.VIEWING.value,
    ]
    stmt = (
        select(Lead)
        .join(Viewing, Viewing.lead_id == Lead.id)
        .where(Lead.status.in_(pre_negotiation_statuses))
        .distinct()
        .order_by(Lead.updated_at.desc())
        .limit(20)
    )
    leads = db.scalars(stmt).all()
    return {
        "tool": "scenario_viewed_not_negotiated",
        "count": len(leads),
        "leads": [{"id": lead.id, "name": lead.name, "status": lead.status} for lead in leads],
    }


def scenario_best_matches_for_client(db: Session, lead_id: int | None = None) -> dict[str, Any]:
    """أفضل توصيات عقارات لعميل معيّن. لو مفيش lead_id، بناخد أعلى عميل سكور كمثال توضيحي."""
    if lead_id is None:
        top_lead = db.scalar(select(Lead).order_by(Lead.lead_score.desc()).limit(1))
        if top_lead is None:
            return {"tool": "match_properties_to_client", "found": False}
        lead_id = top_lead.id
    return _match_properties_to_client(db, lead_id, limit=5)


def scenario_most_likely_to_convert(db: Session) -> dict[str, Any]:
    """العملاء الأقرب للتحويل — سكور عالي ولسه في صفقة نشطة (مش مقفولة)."""
    active_statuses = [
        LeadStatus.QUALIFIED.value,
        LeadStatus.VIEWING.value,
        LeadStatus.NEGOTIATION.value,
        LeadStatus.RESERVATION.value,
    ]
    stmt = (
        select(Lead)
        .where(Lead.status.in_(active_statuses))
        .order_by(Lead.lead_score.desc())
        .limit(20)
    )
    leads = db.scalars(stmt).all()
    return {
        "tool": "scenario_most_likely_to_convert",
        "count": len(leads),
        "leads": [
            {
                "id": lead.id,
                "name": lead.name,
                "status": lead.status,
                "lead_score": lead.lead_score,
            }
            for lead in leads
        ],
    }


def scenario_top_agents_by_conversion(db: Session) -> dict[str, Any]:
    result = get_agent_performance(db, limit=50)
    agents = sorted(result["agents"], key=lambda a: a["conversion_rate_percent"], reverse=True)
    return {"tool": "scenario_top_agents_by_conversion", "agents": agents[:10]}


SCENARIOS: dict[str, dict[str, Any]] = {
    "hot_leads_today": {
        "label_ar": "عملاء ساخنون النهاردة",
        "runner": scenario_hot_leads_today,
    },
    "smouha_3br_under_5m": {
        "label_ar": "عملاء عايزين 3 غرف في سموحة تحت 5 مليون",
        "runner": scenario_smouha_3br_under_5m,
    },
    "overdue_followups": {
        "label_ar": "عملاء عندهم متابعات متأخرة",
        "runner": scenario_overdue_followups,
    },
    "rejected_due_to_price": {
        "label_ar": "عملاء رفضوا عقار بسبب السعر",
        "runner": scenario_rejected_due_to_price,
    },
    "viewed_not_negotiated": {
        "label_ar": "عملاء عاينوا عقار وما تفاوضوش",
        "runner": scenario_viewed_not_negotiated,
    },
    "best_matches_for_client": {
        "label_ar": "أفضل توصيات عقارات لعميل معيّن",
        "runner": scenario_best_matches_for_client,
    },
    "most_likely_to_convert": {
        "label_ar": "العملاء الأقرب للتحويل",
        "runner": scenario_most_likely_to_convert,
    },
    "top_agents_by_conversion": {
        "label_ar": "أفضل الوكلاء بمعدل التحويل",
        "runner": scenario_top_agents_by_conversion,
    },
}
