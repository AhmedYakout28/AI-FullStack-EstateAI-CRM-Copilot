from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user, require_roles
from app.models.agent import Agent
from app.models.user import User
from app.models.deal import Deal
from app.models.enums import DealStage
from app.schemas.agent import AgentOut, AgentCreate, AgentUpdate

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("", response_model=list[AgentOut])
def list_agents(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user), active_only: bool = False) -> list[Agent]:
    stmt = select(Agent).where(Agent.organization_id == user.organization_id)
    if active_only:
        stmt = stmt.where(Agent.is_active)
    stmt = stmt.order_by(Agent.full_name)
    return list(db.scalars(stmt).all())


@router.post("", response_model=AgentOut, status_code=201)
def create_agent(payload: AgentCreate, db: Session = Depends(get_db), user: AuthUser = Depends(require_roles("admin"))) -> Agent:
    email = payload.email.strip().lower()
    if db.scalar(select(Agent.id).where(Agent.email == email)) is not None or db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    agent = Agent(organization_id=user.organization_id, full_name=payload.full_name.strip(), email=email, phone=payload.phone.strip(), hire_date=payload.hire_date, is_active=True, is_demo=False)
    db.add(agent); db.commit(); db.refresh(agent)
    return agent


@router.patch("/{agent_id}", response_model=AgentOut)
def update_agent(agent_id: int, payload: AgentUpdate, db: Session = Depends(get_db), user: AuthUser = Depends(require_roles("admin"))) -> Agent:
    agent = db.scalar(select(Agent).where(Agent.id == agent_id, Agent.organization_id == user.organization_id))
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    updates = payload.model_dump(exclude_unset=True)
    if "email" in updates and updates["email"] is not None:
        email = updates["email"].strip().lower()
        if db.scalar(select(Agent.id).where(Agent.email == email, Agent.id != agent_id)) is not None or db.scalar(select(User.id).where(User.email == email)) is not None:
            raise HTTPException(status_code=409, detail="An account with this email already exists")
        updates["email"] = email
    for field, value in updates.items():
        if isinstance(value, str): value = value.strip()
        setattr(agent, field, value)
    if updates.get("is_active") is False:
        linked = db.scalars(select(User).where(User.organization_id == user.organization_id, User.agent_id == agent.id, User.is_active.is_(True))).all()
        for linked_user in linked:
            linked_user.is_active = False
            linked_user.session_version += 1
    db.commit(); db.refresh(agent)
    return agent


@router.get("/{agent_id}", response_model=AgentOut)
def get_agent(agent_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Agent:
    agent = db.scalar(select(Agent).where(Agent.id == agent_id, Agent.organization_id == user.organization_id))
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.get("/{agent_id}/performance")
def get_agent_performance(agent_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> dict:
    """ملخص أداء حتمي مبني على بيانات الصفقات الفعلية — يُستخدم لاحقًا في
    سيناريو 'Agents with the highest conversion rate'."""
    agent = db.scalar(select(Agent).where(Agent.id == agent_id, Agent.organization_id == user.organization_id))
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    won = case((Deal.stage == DealStage.CLOSED_WON.value, 1), else_=0)
    lost = case((Deal.stage == DealStage.CLOSED_LOST.value, 1), else_=0)

    row = db.execute(
        select(
            func.count(Deal.id),
            func.coalesce(func.sum(won), 0),
            func.coalesce(func.sum(lost), 0),
            func.coalesce(func.sum(Deal.commission_egp), 0),
        ).where(Deal.agent_id == agent_id, Deal.organization_id == user.organization_id)
    ).one()
    total_deals, won_count, lost_count, total_commission = row
    closed = won_count + lost_count
    conversion_rate = round((won_count / closed) * 100, 1) if closed else 0.0

    return {
        "agent_id": agent_id,
        "total_deals": total_deals,
        "won_deals": won_count,
        "lost_deals": lost_count,
        "conversion_rate_percent": conversion_rate,
        "total_commission_egp": total_commission,
    }
