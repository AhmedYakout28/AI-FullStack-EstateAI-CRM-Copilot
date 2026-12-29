from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.models.agent import Agent
from app.models.conversation import Conversation
from app.models.lead import Lead
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginatedResponse
from app.schemas.conversation import ConversationDetailOut, ConversationSummaryOut

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

_PREVIEW_LENGTH = 120


@router.get("", response_model=PaginatedResponse[ConversationSummaryOut])
def list_conversations(
    db: Session = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
    lead_id: int | None = None,
    agent_id: int | None = None,
    search: str | None = Query(default=None, description="بحث بالاسم في العميل"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
) -> PaginatedResponse[ConversationSummaryOut]:
    stmt = select(Conversation).options(selectinload(Conversation.messages)).join(Lead).where(Conversation.organization_id == user.organization_id, Lead.organization_id == user.organization_id)

    if lead_id is not None:
        stmt = stmt.where(Conversation.lead_id == lead_id)
    if agent_id is not None:
        stmt = stmt.where(Conversation.agent_id == agent_id)
    if search:
        stmt = stmt.where(Lead.name.ilike(f"%{search}%"))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = (
        stmt.order_by(Conversation.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    conversations = db.scalars(stmt).unique().all()

    lead_names = {lead.id: lead.name for lead in db.scalars(select(Lead).where(Lead.organization_id == user.organization_id))}
    agent_names = {agent.id: agent.full_name for agent in db.scalars(select(Agent).where(Agent.organization_id == user.organization_id))}

    items = [_to_summary(conv, lead_names, agent_names) for conv in conversations]

    return PaginatedResponse[ConversationSummaryOut](
        items=items, total=total, page=page, page_size=page_size
    )


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(conversation_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> ConversationDetailOut:
    conv = db.scalar(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id, Conversation.organization_id == user.organization_id)
    )
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    lead = db.scalar(select(Lead).where(Lead.id == conv.lead_id, Lead.organization_id == user.organization_id))
    agent = db.scalar(select(Agent).where(Agent.id == conv.agent_id, Agent.organization_id == user.organization_id)) if conv.agent_id else None

    return ConversationDetailOut(
        id=conv.id,
        lead_id=conv.lead_id,
        lead_name=lead.name if lead else "—",
        lead_phone=lead.phone if lead else "—",
        agent_id=conv.agent_id,
        agent_name=agent.full_name if agent else None,
        channel=conv.channel,
        created_at=conv.created_at,
        messages=list(conv.messages),
    )


def _to_summary(
    conv: Conversation, lead_names: dict[int, str], agent_names: dict[int, str]
) -> ConversationSummaryOut:
    messages = conv.messages  # مرتّبة تصاعديًا (sent_at) حسب تعريف العلاقة في الموديل
    last_message = messages[-1] if messages else None

    return ConversationSummaryOut(
        id=conv.id,
        lead_id=conv.lead_id,
        lead_name=lead_names.get(conv.lead_id, "—"),
        agent_id=conv.agent_id,
        agent_name=agent_names.get(conv.agent_id) if conv.agent_id else None,
        channel=conv.channel,
        message_count=len(messages),
        last_message_at=last_message.sent_at if last_message else conv.created_at,
        last_message_preview=(
            (last_message.content[:_PREVIEW_LENGTH] if last_message else "") or "لا توجد رسائل بعد"
        ),
        created_at=conv.created_at,
    )
