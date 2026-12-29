from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.core.tenant import scoped_get, ensure_agent_access
from app.models.enums import LeadSource, LeadStatus, LeadTemperature, PropertyType
from app.models.lead import Lead
from app.models.agent import Agent
from app.models.location import Location
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginatedResponse
from app.schemas.lead import LeadCreate, LeadOut, LeadUpdate
from app.services.entitlements import enforce_limit
from app.services.lead_scoring import score_lead

router = APIRouter(prefix="/api/leads", tags=["leads"])
from app.services.lead_lifecycle import can_transition
def _normalize_contact(value: str | None) -> str | None:
    return "".join(ch for ch in (value or "").strip().lower() if ch.isalnum()) or None



def _apply_lead_score(lead: Lead) -> None:
    result = score_lead(status=LeadStatus(str(lead.status)), purchase_timeline_days=lead.purchase_timeline_days, now=datetime.now(lead.updated_at.tzinfo) if lead.updated_at and lead.updated_at.tzinfo else datetime.utcnow(), last_contact_at=lead.last_contact_at, next_follow_up_at=lead.next_follow_up_at)
    lead.lead_score = result.score
    lead.lead_temperature = result.temperature.value


def _ensure_no_duplicate_lead(db: Session, org_id: int, *, email: str | None, phone: str | None, exclude_id: int | None = None) -> None:
    normalized_email = (email or "").strip().lower() or None
    normalized_phone = _normalize_contact(phone)
    # Serialize duplicate checks per organization so two concurrent requests cannot
    # both pass the read-before-write check. The application-level check remains
    # portable, while the advisory lock closes the race on PostgreSQL.
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:lock_key))"),
        {"lock_key": f"estateai-lead-duplicate:{org_id}"},
    )
    stmt = select(Lead).where(Lead.organization_id == org_id)
    if exclude_id is not None:
        stmt = stmt.where(Lead.id != exclude_id)
    candidates = db.scalars(stmt).all()
    for candidate in candidates:
        if normalized_email and candidate.email and candidate.email.strip().lower() == normalized_email:
            raise HTTPException(status_code=409, detail="A lead with this email already exists in this organization")
        if normalized_phone and _normalize_contact(candidate.phone) == normalized_phone:
            raise HTTPException(status_code=409, detail="A lead with this phone already exists in this organization")




@router.get("", response_model=PaginatedResponse[LeadOut])
def list_leads(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
    status: LeadStatus | None = None,
    temperature: LeadTemperature | None = None,
    source: LeadSource | None = None,
    agent_id: int | None = None,
    location_id: int | None = Query(
        default=None, description="يُطابق أي حي ضمن الأحياء المفضّلة للعميل"
    ),
    property_type: PropertyType | None = None,
    min_budget: int | None = Query(default=None, ge=0),
    max_budget: int | None = Query(default=None, ge=0),
    overdue_only: bool = Query(default=False, description="متابعات فات ميعادها فقط"),
    search: str | None = Query(default=None, description="بحث بالاسم"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
) -> PaginatedResponse[LeadOut]:
    stmt = select(Lead).where(Lead.organization_id == user.organization_id)
    if user.role == "agent":
        stmt = stmt.where(Lead.assigned_agent_id == user.agent_id)

    if status is not None:
        stmt = stmt.where(Lead.status == status.value)
    if temperature is not None:
        stmt = stmt.where(Lead.lead_temperature == temperature.value)
    if source is not None:
        stmt = stmt.where(Lead.source == source.value)
    if agent_id is not None:
        stmt = stmt.where(Lead.assigned_agent_id == agent_id)
    if property_type is not None:
        stmt = stmt.where(Lead.preferred_property_type == property_type.value)
    if location_id is not None:
        stmt = stmt.where(Lead.preferred_location_ids.contains([location_id]))
    if min_budget is not None:
        stmt = stmt.where(Lead.budget_max_egp >= min_budget)
    if max_budget is not None:
        stmt = stmt.where(Lead.budget_min_egp <= max_budget)
    if overdue_only:
        stmt = stmt.where(
            Lead.next_follow_up_at.is_not(None), Lead.next_follow_up_at < datetime.utcnow()
        )
    if search:
        stmt = stmt.where(Lead.name.ilike(f"%{search}%"))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = stmt.order_by(Lead.updated_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = db.scalars(stmt).all()

    return PaginatedResponse[LeadOut](
        items=[LeadOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{lead_id}", response_model=LeadOut)
def get_lead(lead_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Lead:
    lead = scoped_get(db, Lead, lead_id, user)
    ensure_agent_access(user, lead.assigned_agent_id)
    return lead


@router.post("", response_model=LeadOut, status_code=201)
def create_lead(payload: LeadCreate, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Lead:
    enforce_limit(db, user.organization_id, "leads", Lead)
    if user.role == "agent" and payload.assigned_agent_id not in (None, user.agent_id):
        raise HTTPException(status_code=403, detail="Agents can only assign leads to themselves")
    if payload.assigned_agent_id is not None and db.scalar(select(Agent).where(Agent.id == payload.assigned_agent_id, Agent.organization_id == user.organization_id)) is None:
        raise HTTPException(
            status_code=422,
            detail="assigned_agent_id does not reference an existing agent",
        )
    if payload.preferred_location_ids:
        found = db.scalars(
            select(Location.id).where(Location.id.in_(payload.preferred_location_ids))
        ).all()
        if len(set(found)) != len(set(payload.preferred_location_ids)):
            raise HTTPException(
                status_code=422, detail="One or more preferred locations do not exist"
            )

    _ensure_no_duplicate_lead(db, user.organization_id, email=payload.email, phone=payload.phone)

    lead = Lead(
        organization_id=user.organization_id,
        **payload.model_dump(exclude={"preferred_property_type", "source", "purpose"}),
        preferred_property_type=(
            payload.preferred_property_type.value if payload.preferred_property_type else None
        ),
        source=payload.source.value,
        purpose=payload.purpose.value,
        status=LeadStatus.NEW.value,
        lead_score=0,
        lead_temperature=LeadTemperature.COLD.value,
        is_demo=False,  # عميل مُنشأ يدويًا عبر الـ API مش من الـ seed
    )
    db.add(lead)
    db.flush()
    _apply_lead_score(lead)
    db.commit()
    db.refresh(lead)
    return lead


@router.patch("/{lead_id}", response_model=LeadOut)
def update_lead(lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Lead:
    lead = scoped_get(db, Lead, lead_id, user)
    ensure_agent_access(user, lead.assigned_agent_id)

    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates and updates["status"] is not None:
        new_status = updates["status"].value
        if not can_transition(str(lead.status), new_status):
            raise HTTPException(status_code=409, detail=f"Invalid lead status transition: {lead.status} -> {new_status}")
        updates["status"] = new_status


    if "assigned_agent_id" in updates:
        assigned_agent_id = updates["assigned_agent_id"]
        if user.role == "agent" and assigned_agent_id not in (None, user.agent_id):
            raise HTTPException(status_code=403, detail="Agents can only assign leads to themselves")
        if assigned_agent_id is not None and db.scalar(
            select(Agent.id).where(
                Agent.id == assigned_agent_id, Agent.organization_id == user.organization_id
            )
        ) is None:
            raise HTTPException(status_code=422, detail="assigned_agent_id does not reference an agent in this organization")

    if "email" in updates or "phone" in updates:
        _ensure_no_duplicate_lead(db, user.organization_id, email=updates.get("email", lead.email), phone=updates.get("phone", lead.phone), exclude_id=lead.id)

    new_budget_min = updates.get("budget_min_egp", lead.budget_min_egp)
    new_budget_max = updates.get("budget_max_egp", lead.budget_max_egp)
    if new_budget_min > new_budget_max:
        raise HTTPException(
            status_code=422, detail="budget_min_egp cannot be greater than budget_max_egp"
        )

    for field, value in updates.items():
        setattr(lead, field, value)

    _apply_lead_score(lead)
    db.commit()
    db.refresh(lead)
    return lead


@router.delete("/{lead_id}", status_code=204, response_model=None)
def delete_lead(lead_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> None:
    lead = scoped_get(db, Lead, lead_id, user)
    ensure_agent_access(user, lead.assigned_agent_id)
    if user.role == "agent":
        raise HTTPException(status_code=403, detail="Agents cannot permanently delete leads")
    db.delete(lead)
    db.commit()
