from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models.automation import AutomationRule
from app.models.commercial import OrganizationSettings
from app.models.lead import Lead
from app.models.product_features import KnowledgeDocument, MarketingCampaign
from app.models.property import Property
from app.models.user import User

DEFAULT_FEATURES = {
    "ai": True,
    "rag": True,
    "marketing": True,
    "automation": True,
    "advanced_analytics": True,
    "integrations": True,
}

PLAN_LIMITS = {
    "trial": {"users": 5, "leads": 1000, "properties": 1000, "knowledge_documents": 50, "campaigns": 10, "automations": 10},
    "starter": {"users": 10, "leads": 5000, "properties": 5000, "knowledge_documents": 200, "campaigns": 50, "automations": 50},
    "professional": {"users": 50, "leads": 50000, "properties": 50000, "knowledge_documents": 2000, "campaigns": 500, "automations": 200},
    "enterprise": {"users": None, "leads": None, "properties": None, "knowledge_documents": None, "campaigns": None, "automations": None},
}


def get_entitlements(db: Session, org_id: int) -> OrganizationSettings:
    settings = db.get(OrganizationSettings, org_id)
    if settings is None:
        settings = OrganizationSettings(
            organization_id=org_id,
            plan="trial",
            trial_ends_at=datetime.now(UTC) + timedelta(days=14),
            features_json=DEFAULT_FEATURES.copy(),
            limits_json=PLAN_LIMITS["trial"].copy(),
        )
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def _assert_trial_active(settings: OrganizationSettings) -> None:
    if settings.plan == "trial" and settings.trial_ends_at and settings.trial_ends_at <= datetime.now(UTC):
        raise HTTPException(status_code=403, detail="Trial period has expired")


def require_feature(db: Session, org_id: int, feature: str) -> None:
    settings = get_entitlements(db, org_id)
    _assert_trial_active(settings)
    if not (settings.features_json or {}).get(feature, False):
        raise HTTPException(status_code=403, detail=f"Feature '{feature}' is not enabled for this organization")


def enforce_limit(db: Session, org_id: int, resource: str, model: type) -> None:
    settings = get_entitlements(db, org_id)
    _assert_trial_active(settings)
    limit = (settings.limits_json or PLAN_LIMITS.get(settings.plan, {})).get(resource)
    if limit is None:
        return
    # Serialize concurrent creates for the same organization/resource so a plan limit
    # cannot be exceeded by two requests racing between COUNT and INSERT.
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:lock_key))"),
        {"lock_key": f"estateai-limit:{org_id}:{resource}"},
    )
    count = db.scalar(
        select(func.count()).select_from(model).where(model.organization_id == org_id)
    ) or 0
    if count >= int(limit):
        raise HTTPException(status_code=403, detail=f"{resource} limit reached for the {settings.plan} plan")
