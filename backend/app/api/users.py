from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import AuthUser, get_current_user, hash_password, require_roles
from app.db.database import get_db
from app.models.agent import Agent
from app.models.user import User
from app.schemas.users import UserAdminOut, UserCreate, UserUpdate
from app.services.entitlements import enforce_limit

router = APIRouter(prefix="/api/users", tags=["users"])


def _validate_agent(db: Session, org_id: int, agent_id: int | None) -> None:
    if agent_id is None:
        return
    if db.scalar(select(Agent.id).where(Agent.id == agent_id, Agent.organization_id == org_id)) is None:
        raise HTTPException(status_code=422, detail="agent_id does not reference an agent in this organization")


@router.get("", response_model=list[UserAdminOut])
def list_users(db: Session = Depends(get_db), user: AuthUser = Depends(require_roles("admin", "manager"))) -> list[User]:
    rows = db.scalars(
        select(User).where(User.organization_id == user.organization_id).order_by(User.full_name)
    ).all()
    return list(rows)


@router.post("", response_model=UserAdminOut, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(require_roles("admin")),
) -> User:
    enforce_limit(db, user.organization_id, "users", User)
    email = payload.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status_code=409, detail="A user with this email already exists")
    _validate_agent(db, user.organization_id, payload.agent_id)
    if payload.role == "agent" and payload.agent_id is None:
        raise HTTPException(status_code=422, detail="Agent users must be linked to an agent")
    if payload.role != "agent" and payload.agent_id is not None:
        raise HTTPException(status_code=422, detail="Only agent users can be linked to an agent")
    new_user = User(
        organization_id=user.organization_id,
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=payload.role,
        agent_id=payload.agent_id,
        is_active=True,
        is_demo=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.patch("/{user_id}", response_model=UserAdminOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    user: AuthUser = Depends(require_roles("admin")),
) -> User:
    target = db.scalar(select(User).where(User.id == user_id, User.organization_id == user.organization_id))
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    updates = payload.model_dump(exclude_unset=True)
    if target.id == user.id and updates.get("is_active") is False:
        raise HTTPException(status_code=422, detail="You cannot deactivate your own account")
    new_role = updates.get("role", target.role)
    if target.role == "admin" and ((new_role != "admin") or updates.get("is_active") is False) and target.is_active:
        active_admins = db.scalar(
            select(func.count()).select_from(User).where(
                User.organization_id == user.organization_id, User.role == "admin", User.is_active.is_(True)
            )
        ) or 0
        if active_admins <= 1:
            raise HTTPException(status_code=409, detail="The organization must keep at least one active admin")
    new_agent_id = updates.get("agent_id", target.agent_id)
    if new_role == "agent" and new_agent_id is None:
        raise HTTPException(status_code=422, detail="Agent users must be linked to an agent")
    if new_role != "agent" and new_agent_id is not None:
        raise HTTPException(status_code=422, detail="Only agent users can be linked to an agent")
    _validate_agent(db, user.organization_id, new_agent_id)
    if "password" in updates:
        target.password_hash = hash_password(updates.pop("password"))
        target.session_version += 1
    if "is_active" in updates and updates["is_active"] is False and target.is_active:
        target.session_version += 1
    for key, value in updates.items():
        setattr(target, key, value)
    db.commit()
    db.refresh(target)
    return target
