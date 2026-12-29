from __future__ import annotations
from typing import TypeVar, Type
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.core.security import AuthUser

T = TypeVar('T')

def scoped_get(db: Session, model: Type[T], row_id: int, user: AuthUser) -> T:
    row = db.scalar(select(model).where(model.id == row_id, model.organization_id == user.organization_id))
    if row is None:
        raise HTTPException(status_code=404, detail='Record not found')
    return row

def ensure_agent_access(user: AuthUser, assigned_agent_id: int | None) -> None:
    if user.role == 'agent' and user.agent_id != assigned_agent_id:
        raise HTTPException(status_code=403, detail='This record is not assigned to your agent account')
