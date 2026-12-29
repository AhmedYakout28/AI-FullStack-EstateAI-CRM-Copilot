from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker, with_loader_criteria
from sqlalchemy import inspect
from datetime import date, datetime
from enum import Enum

from app.core.config import get_settings
from app.core.security import get_current_user, get_request_id

settings = get_settings()
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Models whose records belong to exactly one organization. Location is intentionally
# shared because Alexandria geography is reference data.
_ORG_MODELS = ()


def _org_models():
    from app.models.agent import Agent
    from app.models.audit_log import AuditLog
    from app.models.ai_interaction import AIInteraction
    from app.models.deal import Deal
    from app.models.lead import Lead, LeadActivity, LeadNote
    from app.models.property import Property
    from app.models.task import Task
    from app.models.user import User
    from app.models.viewing import Viewing
    from app.models.conversation import Conversation
    from app.models.product_features import LeadSourceConnection, ImportJob, MediaAsset, KnowledgeDocument, KnowledgeChunk, MarketingCampaign, MarketingContent
    from app.models.automation import AutomationRule, AutomationRun
    from app.models.commercial import OrganizationSettings
    from app.models.onboarding import OrganizationInvitation
    return (Agent, AuditLog, AIInteraction, Deal, Lead, LeadActivity, LeadNote, Property, Task, User, Viewing, Conversation, LeadSourceConnection, ImportJob, MediaAsset, KnowledgeDocument, KnowledgeChunk, MarketingCampaign, MarketingContent, AutomationRule, AutomationRun, OrganizationSettings)


@event.listens_for(Session, "do_orm_execute")
def _enforce_organization_scope(execute_state):
    if not execute_state.is_select or execute_state.execution_options.get("skip_org_scope"):
        return
    try:
        user = get_current_user()
    except Exception:
        user = None
    scoped_org_id = execute_state.session.info.get("organization_id") or (user.organization_id if user else None)
    if scoped_org_id is None:
        return

    from app.models.agent import Agent
    from app.models.ai_interaction import AIInteraction
    from app.models.deal import Deal
    from app.models.lead import Lead, LeadActivity, LeadNote
    from app.models.property import Property
    from app.models.task import Task
    from app.models.user import User
    from app.models.viewing import Viewing
    from app.models.conversation import Conversation
    from app.models.product_features import LeadSourceConnection, ImportJob, MediaAsset, KnowledgeDocument, KnowledgeChunk, MarketingCampaign, MarketingContent
    from app.models.automation import AutomationRule, AutomationRun
    from app.models.commercial import OrganizationSettings
    from app.models.onboarding import OrganizationInvitation
    scoped = (Agent, AIInteraction, Deal, Lead, LeadActivity, LeadNote, Property, Task, Viewing, Conversation, User, LeadSourceConnection, ImportJob, MediaAsset, KnowledgeDocument, KnowledgeChunk, MarketingCampaign, MarketingContent, AutomationRule, AutomationRun, OrganizationSettings, OrganizationInvitation)
    stmt = execute_state.statement
    for model in scoped:
        if user is not None and not execute_state.session.info.get("organization_id") and user.role == "agent" and user.agent_id is not None:
            if model is Lead:
                stmt = stmt.options(with_loader_criteria(model, lambda cls: (cls.organization_id == scoped_org_id) & (cls.assigned_agent_id == user.agent_id), include_aliases=True))
            elif hasattr(model, "agent_id"):
                stmt = stmt.options(with_loader_criteria(model, lambda cls: (cls.organization_id == scoped_org_id) & (cls.agent_id == user.agent_id), include_aliases=True))
            else:
                stmt = stmt.options(with_loader_criteria(model, lambda cls: cls.organization_id == scoped_org_id, include_aliases=True))
        else:
            stmt = stmt.options(with_loader_criteria(model, lambda cls: cls.organization_id == scoped_org_id, include_aliases=True))
    execute_state.statement = stmt


@event.listens_for(Session, "before_flush")
def _assign_and_validate_org(session: Session, flush_context, instances):
    try:
        user = get_current_user()
    except Exception:
        user = None
    org_id = session.info.get("organization_id") or (user.organization_id if user else None)
    if not org_id:
        return
    for obj in session.new:
        if hasattr(obj, "organization_id"):
            current_org = getattr(obj, "organization_id", None)
            if current_org is None:
                obj.organization_id = org_id
            elif current_org != org_id:
                raise ValueError("Cross-organization record creation is forbidden")
    for obj in list(session.dirty) + list(session.deleted):
        if hasattr(obj, "organization_id") and getattr(obj, "organization_id", org_id) != org_id:
            raise ValueError("Cross-organization record access is forbidden")

def _audit_value(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, list):
        return [_audit_value(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _audit_value(v) for k, v in value.items()}
    return str(value)

@event.listens_for(Session, "after_flush")
def _audit_business_changes(session: Session, flush_context):
    if session.info.get("audit_in_progress"):
        return
    try:
        user = get_current_user()
    except Exception:
        user = None
    if user is None:
        return
    request_id = get_request_id()
    from app.models.audit_log import AuditLog
    from app.models.organization import Organization
    from app.models.user import User
    from app.models.commercial import OrganizationSettings
    tracked = {m for m in _org_models() if m not in {AuditLog, User, OrganizationSettings}}
    entries = []
    for obj in list(session.new):
        if type(obj) in tracked:
            snapshot = {attr.key: _audit_value(getattr(obj, attr.key, None)) for attr in inspect(obj).mapper.column_attrs}
            entries.append(AuditLog(organization_id=user.organization_id, user_id=user.id, entity_type=type(obj).__name__, entity_id=getattr(obj, "id", None), action="created", metadata_json={"after": snapshot}, request_id=request_id))
    for obj in list(session.dirty):
        if type(obj) in tracked and session.is_modified(obj, include_collections=False):
            changed: dict[str, object] = {}
            for attr in inspect(obj).mapper.column_attrs:
                history = inspect(obj).attrs[attr.key].history
                if history.has_changes():
                    old_value = history.deleted[0] if history.deleted else None
                    new_value = history.added[0] if history.added else getattr(obj, attr.key, None)
                    changed[attr.key] = {"before": _audit_value(old_value), "after": _audit_value(new_value)}
            entries.append(AuditLog(
                organization_id=user.organization_id, user_id=user.id,
                entity_type=type(obj).__name__, entity_id=getattr(obj, "id", None),
                action="updated", metadata_json={"changes": changed}, request_id=request_id,
            ))
    for obj in list(session.deleted):
        if type(obj) in tracked:
            snapshot = {attr.key: _audit_value(getattr(obj, attr.key, None)) for attr in inspect(obj).mapper.column_attrs}
            entries.append(AuditLog(
                organization_id=user.organization_id, user_id=user.id,
                entity_type=type(obj).__name__, entity_id=getattr(obj, "id", None),
                action="deleted", metadata_json={"before": snapshot}, request_id=request_id,
            ))
    if entries:
        session.info["audit_in_progress"] = True
        session.add_all(entries)
        session.info["audit_in_progress"] = False
