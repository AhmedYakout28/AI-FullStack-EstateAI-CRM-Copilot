"""
منسّق عملية الـ seed الكاملة. الأمر الوحيد المطلوب من المستخدم:

    python -m app.seed

بيعمل: مسح بيانات الديمو القديمة -> توليد المواقع -> الوكلاء -> العقارات ->
العملاء -> الأنشطة/المهام -> المعاينات/الصفقات -> المحادثات -> سجل AI -> تقرير جودة.

Seed ثابت (DEMO_SEED من الإعدادات) يعني نفس النتيجة بالظبط في كل تشغيل، إلا لو
اتغيّر عدد العقارات/العملاء المطلوب.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.database import SessionLocal
from app.models.agent import Agent
from app.models.ai_interaction import AIInteraction
from app.models.conversation import Conversation, ConversationMessage
from app.models.deal import Deal
from app.models.lead import Lead, LeadActivity, LeadNote
from app.models.location import Location
from app.models.organization import Organization
from app.models.user import User
from app.core.security import hash_password
from app.models.property import Property
from app.models.task import Task
from app.models.viewing import Viewing
from app.seed.gen_agents import generate_agents
from app.seed.gen_conversations import generate_ai_interactions, generate_conversations
from app.seed.gen_engagement import generate_activities_and_tasks, generate_viewings_and_deals
from app.seed.gen_leads import generate_leads
from app.seed.gen_locations import seed_locations
from app.seed.gen_properties import generate_synthetic_property_records, materialize_properties
from app.seed.quality import run_quality_checks

# ترتيب المسح: الأبناء قبل الآباء عشان نتجنب مشاكل الـ foreign keys بغض النظر
# عن إعدادات cascade في كل جدول.
_CLEAR_ORDER = [
    ConversationMessage,
    AIInteraction,
    Deal,
    Viewing,
    Task,
    LeadNote,
    LeadActivity,
    Conversation,
    Lead,
    Property,
    Location,
    Agent,
]


@dataclass(frozen=True)
class SeedResult:
    """نتيجة تشغيل الـ seed — تُستخدم من الـ CLI (`python -m app.seed`) ومن
    `/api/demo/regenerate` بنفس الشكل بالظبط، عشان مفيش منطق مكرر بين الاتنين."""

    counts: dict[str, int] = field(default_factory=dict)
    passed: bool = True
    issues: list[str] = field(default_factory=list)
    elapsed_seconds: float = 0.0
    demo_seed: int = 0


def ensure_demo_organization(db: Session) -> Organization:
    settings = get_settings()
    org = db.query(Organization).filter(Organization.slug == settings.DEMO_ORGANIZATION_SLUG).first()
    if org is None:
        org = Organization(name=settings.DEMO_ORGANIZATION_NAME, slug=settings.DEMO_ORGANIZATION_SLUG)
        db.add(org)
        db.flush()
    return org

def ensure_demo_users(db: Session, org: Organization) -> None:
    settings = get_settings()
    demo_users = [
        (settings.DEMO_ADMIN_EMAIL, "EstateAI Admin", "admin", None),
        ("manager@estateai.demo", "EstateAI Manager", "manager", None),
        ("agent@estateai.demo", "EstateAI Agent", "agent", None),
    ]
    for email, name, role, agent_id in demo_users:
        existing = db.query(User).filter(User.email == email).first()
        if existing is None:
            existing = User(organization_id=org.id, email=email, password_hash=hash_password(settings.DEMO_ADMIN_PASSWORD), full_name=name, role=role, agent_id=agent_id, is_demo=True)
            db.add(existing)
        if role == "agent" and existing.agent_id is None:
            first_agent = db.query(Agent).filter(Agent.organization_id == org.id, Agent.is_demo.is_(True)).order_by(Agent.id).first()
            if first_agent is not None:
                existing.agent_id = first_agent.id
    db.flush()

def clear_demo_data(db: Session, organization_id: int | None = None) -> None:
    """Delete demo-owned records only, preserving all non-demo CRM data.

    This function intentionally does not commit. Callers decide transaction boundaries
    so a failed regeneration can roll back the deletion together with generated data.
    """
    for model in _CLEAR_ORDER:
        is_demo = getattr(model, "is_demo", None)
        if is_demo is None:
            # Location is shared by demo and real records; never bulk-delete it.
            continue
        stmt = delete(model).where(is_demo.is_(True))
        if organization_id is not None and hasattr(model, "organization_id"):
            stmt = stmt.where(model.organization_id == organization_id)
        db.execute(stmt)


def run_seed(verbose: bool = True, organization_id: int | None = None) -> SeedResult:
    settings = get_settings()
    rng = random.Random(settings.DEMO_SEED)
    now = datetime.utcnow()
    started = time.monotonic()

    def log(msg: str) -> None:
        if verbose:
            print(msg)

    db = SessionLocal()
    demo_org = None
    try:
        if organization_id is None:
            demo_org = ensure_demo_organization(db)
            organization_id = demo_org.id
            ensure_demo_users(db, demo_org)
        db.info["organization_id"] = organization_id
        db.commit()
        log(f"[seed] clearing existing demo data (seed={settings.DEMO_SEED}) ...")
        clear_demo_data(db, organization_id)

        log("[seed] locations (Alexandria zones/neighborhoods) ...")
        neighborhoods = seed_locations(db)

        log(f"[seed] agents (n={settings.DEMO_AGENTS_COUNT}) ...")
        agents = generate_agents(db, rng, settings.DEMO_AGENTS_COUNT)

        log(f"[seed] properties (n={settings.DEMO_PROPERTIES_COUNT}) ...")
        raw_records = generate_synthetic_property_records(
            rng, neighborhoods, settings.DEMO_PROPERTIES_COUNT
        )
        properties = materialize_properties(db, rng, raw_records, neighborhoods)

        log(f"[seed] leads (n={settings.DEMO_LEADS_COUNT}) ...")
        leads = generate_leads(db, rng, settings.DEMO_LEADS_COUNT, neighborhoods, agents)

        log("[seed] lead activities + follow-up tasks ...")
        activities, tasks, matched_property_by_lead = generate_activities_and_tasks(
            db, rng, leads, properties, agents, now
        )

        log("[seed] viewings + deals ...")
        viewings, deals = generate_viewings_and_deals(
            db, rng, leads, properties, matched_property_by_lead, now
        )

        log("[seed] conversations + messages ...")
        conversations, message_count = generate_conversations(db, rng, leads, agents, now)

        log("[seed] AI copilot audit log (synthetic, no real OpenRouter calls) ...")
        ai_interactions = generate_ai_interactions(db, rng, leads, agents, count=120, now=now)

        db.commit()

        zone_count = len({n.location.parent_id for n in neighborhoods})
        counts = {
            "locations": len(neighborhoods) + zone_count,
            "agents": len(agents),
            "properties": len(properties),
            "leads": len(leads),
            "lead_activities": len(activities),
            "tasks": len(tasks),
            "viewings": len(viewings),
            "deals": len(deals),
            "conversations": len(conversations),
            "conversation_messages": message_count,
            "ai_interactions": len(ai_interactions),
        }
        report = run_quality_checks(db, counts)
        if verbose:
            report.print()

        elapsed = time.monotonic() - started
        log(f"[seed] done in {elapsed:.1f}s.")

        return SeedResult(
            counts=counts,
            passed=report.passed,
            issues=report.issues,
            elapsed_seconds=round(elapsed, 2),
            demo_seed=settings.DEMO_SEED,
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    result = run_seed()
    if not result.passed:
        raise SystemExit(1)
