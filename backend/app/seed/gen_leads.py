"""توليد عملاء (Leads) صناعيين موزّعين على الـ 10 شخصيات (personas.py)."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.enums import LeadSource, LeadStatus, PropertyType
from app.models.lead import Lead
from app.seed.gen_locations import SeededNeighborhood
from app.seed.ids import demo_email, demo_phone, demo_public_id
from app.seed.name_pools import FAMILY_NAMES, FEMALE_FIRST_NAMES, MALE_FIRST_NAMES
from app.seed.personas import PERSONAS, Persona
from app.services.lead_scoring import score_lead

_SOURCE_PROFILE: list[tuple[LeadSource, float]] = [
    (LeadSource.FACEBOOK, 0.25),
    (LeadSource.PROPERTY_PORTAL, 0.20),
    (LeadSource.WEBSITE, 0.18),
    (LeadSource.REFERRAL, 0.15),
    (LeadSource.INSTAGRAM, 0.12),
    (LeadSource.PHONE_INQUIRY, 0.06),
    (LeadSource.WALK_IN, 0.04),
]

# توزيع واقعي لقمع مبيعات (funnel): أغلب العملاء لسه في البداية
_STATUS_PROFILE: list[tuple[LeadStatus, float]] = [
    (LeadStatus.NEW, 0.22),
    (LeadStatus.CONTACTED, 0.20),
    (LeadStatus.QUALIFIED, 0.16),
    (LeadStatus.VIEWING, 0.12),
    (LeadStatus.NEGOTIATION, 0.10),
    (LeadStatus.RESERVATION, 0.06),
    (LeadStatus.CLOSED_WON, 0.08),
    (LeadStatus.CLOSED_LOST, 0.06),
]

# شخصية "قرار عاجل" تكون متقدمة أكتر في الـ pipeline غالبًا
_URGENT_STATUS_PROFILE: list[tuple[LeadStatus, float]] = [
    (LeadStatus.NEW, 0.05),
    (LeadStatus.CONTACTED, 0.10),
    (LeadStatus.QUALIFIED, 0.15),
    (LeadStatus.VIEWING, 0.20),
    (LeadStatus.NEGOTIATION, 0.22),
    (LeadStatus.RESERVATION, 0.13),
    (LeadStatus.CLOSED_WON, 0.10),
    (LeadStatus.CLOSED_LOST, 0.05),
]

_APT = PropertyType.APARTMENT
_STU = PropertyType.STUDIO
_DUP = PropertyType.DUPLEX
_PEN = PropertyType.PENTHOUSE
_VIL = PropertyType.VILLA
_TWN = PropertyType.TOWNHOUSE

_TYPE_BY_PERSONA: dict[str, list[tuple[PropertyType, float]]] = {
    "first_time_buyer": [(_APT, 0.7), (_STU, 0.3)],
    "investor": [(_APT, 0.6), (_STU, 0.25), (_DUP, 0.15)],
    "family_upgrading": [(_APT, 0.5), (_DUP, 0.35), (_TWN, 0.15)],
    "relocating_to_alex": [(_APT, 0.75), (_DUP, 0.25)],
    "luxury_buyer": [(_PEN, 0.4), (_VIL, 0.35), (_DUP, 0.25)],
    "budget_conscious": [(_STU, 0.45), (_APT, 0.55)],
    "sea_view_seeker": [(_APT, 0.6), (_PEN, 0.25), (_DUP, 0.15)],
    "needs_elevator": [(_APT, 0.85), (_DUP, 0.15)],
    "needs_furnished": [(_APT, 0.7), (_STU, 0.3)],
    "urgent_timeline": [(_APT, 0.8), (_STU, 0.2)],
}


def _weighted(rng: random.Random, options: list[tuple]):
    weights = [o[1] for o in options]
    return rng.choices(options, weights=weights, k=1)[0][0]


def _persona_sequence(count: int, rng: random.Random) -> list[Persona]:
    """يوزّع العدد على الـ 10 شخصيات بالتساوي تقريبًا، ثم يخلط الترتيب."""
    base = count // len(PERSONAS)
    remainder = count % len(PERSONAS)
    sequence: list[Persona] = []
    for i, persona in enumerate(PERSONAS):
        n = base + (1 if i < remainder else 0)
        sequence.extend([persona] * n)
    rng.shuffle(sequence)
    return sequence


def generate_leads(
    db: Session,
    rng: random.Random,
    count: int,
    neighborhoods: list[SeededNeighborhood],
    agents: list[Agent],
) -> list[Lead]:
    now = datetime.utcnow()
    active_agents = [a for a in agents if a.is_active] or agents
    coastal = [nb for nb in neighborhoods if nb.seed.is_coastal]

    leads: list[Lead] = []
    for i, persona in enumerate(_persona_sequence(count, rng), start=1):
        is_male = rng.random() < 0.5
        first = rng.choice(MALE_FIRST_NAMES if is_male else FEMALE_FIRST_NAMES)
        family = rng.choice(FAMILY_NAMES)

        target_price = rng.uniform(persona.budget_min, persona.budget_max)
        budget_min = int(round(target_price * 0.85 / 50_000) * 50_000)
        budget_max = int(round(target_price * 1.15 / 50_000) * 50_000)

        pool = coastal if persona.prefers_coastal and coastal else neighborhoods
        n_locations = rng.randint(1, 3)
        chosen = rng.sample(pool, k=min(n_locations, len(pool)))
        preferred_location_ids = [nb.location.id for nb in chosen]

        type_profile = _TYPE_BY_PERSONA.get(persona.key, [(PropertyType.APARTMENT, 1.0)])
        preferred_property_type = _weighted(rng, type_profile)
        preferred_bedrooms = _bedrooms_for(persona, preferred_property_type, rng)

        source = _weighted(rng, _SOURCE_PROFILE)
        status_profile = _URGENT_STATUS_PROFILE if persona.urgent else _STATUS_PROFILE
        status = _weighted(rng, status_profile)

        requires_elevator = persona.requires_elevator or rng.random() < 0.08
        requires_furnished = persona.requires_furnished or rng.random() < 0.08
        requires_sea_view = persona.requires_sea_view or rng.random() < 0.08

        created_at = now - timedelta(days=rng.randint(1, 200), hours=rng.randint(0, 23))
        last_contact_at, next_follow_up_at = _contact_timeline(status, created_at, now, rng)

        result = score_lead(
            status=status,
            purchase_timeline_days=rng.randint(*persona.timeline_days_range),
            now=now,
            last_contact_at=last_contact_at,
            next_follow_up_at=next_follow_up_at,
        )

        lead = Lead(
            name=f"{first} {family}",
            email=demo_email(first, i),
            phone=demo_phone(2000 + i),
            source=source.value,
            budget_min_egp=budget_min,
            budget_max_egp=budget_max,
            preferred_location_ids=preferred_location_ids,
            preferred_property_type=preferred_property_type.value,
            preferred_bedrooms=preferred_bedrooms,
            purpose=persona.purpose,
            purchase_timeline_days=rng.randint(*persona.timeline_days_range),
            status=status.value,
            lead_score=result.score,
            lead_temperature=result.temperature.value,
            assigned_agent_id=rng.choice(active_agents).id,
            requires_elevator=requires_elevator,
            requires_furnished=requires_furnished,
            requires_sea_view=requires_sea_view,
            last_contact_at=last_contact_at,
            next_follow_up_at=next_follow_up_at,
            is_demo=True,
            demo_public_id=demo_public_id("LEAD", i),
            demo_persona=persona.key,
            created_at=created_at,
            updated_at=created_at,
        )
        db.add(lead)
        leads.append(lead)

    db.flush()
    return leads


def _bedrooms_for(persona: Persona, ptype: PropertyType, rng: random.Random) -> int:
    if ptype == PropertyType.STUDIO:
        return rng.choice([0, 1])
    if persona.key == "family_upgrading":
        return rng.randint(3, 4)
    if persona.key == "luxury_buyer":
        return rng.randint(3, 5)
    if persona.key == "budget_conscious":
        return rng.randint(1, 2)
    return rng.randint(1, 3)


def _contact_timeline(
    status: LeadStatus, created_at: datetime, now: datetime, rng: random.Random
) -> tuple[datetime | None, datetime | None]:
    """يبني last_contact_at و next_follow_up_at بشكل واقعي حسب المرحلة، مع نسبة
    من العملاء عندهم متابعة متأخرة (overdue) لاختبار سيناريو 'Clients with overdue
    follow-ups' في المواصفة."""
    if status == LeadStatus.NEW:
        return None, now + timedelta(days=rng.randint(0, 3))

    last_contact_at = created_at + timedelta(days=rng.randint(0, max(1, (now - created_at).days)))
    if last_contact_at > now:
        last_contact_at = now

    if status in (LeadStatus.CLOSED_WON, LeadStatus.CLOSED_LOST):
        return last_contact_at, None

    # ~30% من العملاء النشطين عندهم متابعة اتأخرت عن معادها
    if rng.random() < 0.3:
        next_follow_up_at = now - timedelta(days=rng.randint(1, 10))
    else:
        next_follow_up_at = now + timedelta(days=rng.randint(0, 14))

    return last_contact_at, next_follow_up_at
