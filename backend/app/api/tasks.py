from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.core.tenant import scoped_get
from app.models.enums import TaskStatus, TaskType
from app.models.task import Task
from app.models.lead import Lead
from app.models.agent import Agent
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginatedResponse
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=PaginatedResponse[TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
    agent_id: int | None = None,
    lead_id: int | None = None,
    status: TaskStatus | None = None,
    task_type: TaskType | None = None,
    overdue_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
) -> PaginatedResponse[TaskOut]:
    stmt = select(Task).where(Task.organization_id == user.organization_id)
    if user.role == "agent":
        stmt = stmt.where(Task.agent_id == user.agent_id)

    if agent_id is not None:
        stmt = stmt.where(Task.agent_id == agent_id)
    if lead_id is not None:
        stmt = stmt.where(Task.lead_id == lead_id)
    if status is not None:
        stmt = stmt.where(Task.status == status.value)
    if task_type is not None:
        stmt = stmt.where(Task.task_type == task_type.value)
    if overdue_only:
        stmt = stmt.where(
            Task.due_at < datetime.utcnow(),
            Task.status.in_([TaskStatus.PENDING.value, TaskStatus.OVERDUE.value]),
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = stmt.order_by(Task.due_at.asc()).offset((page - 1) * page_size).limit(page_size)
    items = db.scalars(stmt).all()

    return PaginatedResponse[TaskOut](
        items=[TaskOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Task:
    task = scoped_get(db, Task, task_id, user)
    if user.role == "agent" and task.agent_id != user.agent_id:
        raise HTTPException(status_code=403, detail="Task is assigned to another agent")
    return task


@router.post("", response_model=TaskOut, status_code=201)
def create_task(payload: TaskCreate, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Task:
    if db.scalar(select(Lead).where(Lead.id == payload.lead_id, Lead.organization_id == user.organization_id)) is None:
        raise HTTPException(status_code=422, detail="lead_id does not reference an existing lead")
    if user.role == "agent" and payload.agent_id != user.agent_id:
        raise HTTPException(status_code=403, detail="Agents can only create tasks for themselves")
    if db.scalar(select(Agent).where(Agent.id == payload.agent_id, Agent.organization_id == user.organization_id)) is None:
        raise HTTPException(status_code=422, detail="agent_id does not reference an existing agent")

    task = Task(
        organization_id=user.organization_id,
        **payload.model_dump(exclude={"task_type"}),
        task_type=payload.task_type.value,
        status=TaskStatus.PENDING.value,
        is_demo=False,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskUpdate, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.organization_id == user.organization_id))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    if user.role == "agent" and task.agent_id != user.agent_id:
        raise HTTPException(status_code=403, detail="Agents can only modify their own tasks")

    updates = payload.model_dump(exclude_unset=True)
    if updates.get("status") is not None:
        updates["status"] = updates["status"].value
        if updates["status"] == TaskStatus.DONE.value and task.completed_at is None:
            task.completed_at = datetime.utcnow()

    for field, value in updates.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204, response_model=None)
def delete_task(task_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> None:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.organization_id == user.organization_id))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
