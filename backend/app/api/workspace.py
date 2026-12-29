from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.security import AuthUser, get_current_user
from app.core.tenant import ensure_agent_access
from app.db.database import get_db
from app.models.agent import Agent
from app.models.conversation import Conversation
from app.models.deal import Deal
from app.models.lead import Lead, LeadActivity, LeadNote
from app.models.location import Location
from app.models.product_features import MediaAsset
from app.models.property import Property
from app.models.task import Task
from app.models.viewing import Viewing
from app.services.lead_scoring import score_lead
from app.services.property_matching import match_properties
from app.models.enums import LeadStatus, PropertyAvailability
from datetime import UTC, datetime

router = APIRouter(prefix='/api/workspace', tags=['workspace'])


def _lead_base(lead: Lead) -> dict:
    return {
        'id': lead.id, 'name': lead.name, 'email': lead.email, 'phone': lead.phone,
        'source': lead.source, 'status': lead.status, 'lead_score': lead.lead_score,
        'lead_temperature': lead.lead_temperature, 'budget_min_egp': lead.budget_min_egp,
        'budget_max_egp': lead.budget_max_egp, 'preferred_location_ids': lead.preferred_location_ids,
        'preferred_property_type': lead.preferred_property_type, 'preferred_bedrooms': lead.preferred_bedrooms,
        'purpose': lead.purpose, 'purchase_timeline_days': lead.purchase_timeline_days,
        'requires_elevator': lead.requires_elevator, 'requires_furnished': lead.requires_furnished,
        'requires_sea_view': lead.requires_sea_view, 'assigned_agent_id': lead.assigned_agent_id,
        'last_contact_at': lead.last_contact_at, 'next_follow_up_at': lead.next_follow_up_at,
        'created_at': lead.created_at, 'updated_at': lead.updated_at,
    }


def _property_base(prop: Property) -> dict:
    return {
        'id': prop.id, 'title': prop.title, 'description': prop.description,
        'location_id': prop.location_id, 'location_name_ar': prop.location.name_ar if prop.location else None,
        'location_name_en': prop.location.name_en if prop.location else None,
        'property_type': prop.property_type, 'price_egp': prop.price_egp, 'area_sqm': prop.area_sqm,
        'bedrooms': prop.bedrooms, 'bathrooms': prop.bathrooms, 'floor': prop.floor,
        'total_floors': prop.total_floors, 'building_age_years': prop.building_age_years,
        'finishing_status': prop.finishing_status, 'has_elevator': prop.has_elevator,
        'is_furnished': prop.is_furnished, 'has_sea_view': prop.has_sea_view,
        'has_balcony': prop.has_balcony, 'has_parking': prop.has_parking,
        'availability': prop.availability, 'seller_type': prop.seller_type,
        'commission_percent': float(prop.commission_percent or 0), 'created_at': prop.created_at,
        'updated_at': prop.updated_at,
    }


@router.get('/leads/{lead_id}')
def lead_workspace(lead_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == user.organization_id))
    if lead is None:
        raise HTTPException(404, 'Lead not found')
    ensure_agent_access(user, lead.assigned_agent_id)

    score = score_lead(
        status=LeadStatus(lead.status), purchase_timeline_days=lead.purchase_timeline_days,
        now=datetime.now(UTC), last_contact_at=lead.last_contact_at,
        next_follow_up_at=lead.next_follow_up_at,
    )
    locations = []
    if lead.preferred_location_ids:
        locations = db.scalars(select(Location).where(Location.id.in_(lead.preferred_location_ids))).all()

    activities = db.scalars(select(LeadActivity).where(
        LeadActivity.organization_id == user.organization_id, LeadActivity.lead_id == lead.id
    ).order_by(LeadActivity.occurred_at.desc()).limit(100)).all()
    notes = db.scalars(select(LeadNote).where(
        LeadNote.organization_id == user.organization_id, LeadNote.lead_id == lead.id
    ).order_by(LeadNote.created_at.desc()).limit(100)).all()
    tasks = db.scalars(select(Task).where(
        Task.organization_id == user.organization_id, Task.lead_id == lead.id
    ).order_by(Task.due_at.asc()).limit(100)).all()
    viewings = db.scalars(select(Viewing).options(joinedload(Viewing.property)).where(
        Viewing.organization_id == user.organization_id, Viewing.lead_id == lead.id
    ).order_by(Viewing.scheduled_at.desc()).limit(50)).unique().all()
    deals = db.scalars(select(Deal).options(joinedload(Deal.property)).where(
        Deal.organization_id == user.organization_id, Deal.lead_id == lead.id
    ).order_by(Deal.updated_at.desc()).limit(50)).unique().all()
    conversations = db.scalars(select(Conversation).options(selectinload(Conversation.messages)).where(
        Conversation.organization_id == user.organization_id, Conversation.lead_id == lead.id
    ).order_by(Conversation.created_at.desc()).limit(20)).unique().all()

    candidates = db.scalars(select(Property).options(joinedload(Property.location)).where(
        Property.organization_id == user.organization_id,
        Property.availability == PropertyAvailability.AVAILABLE.value,
    )).unique().all()
    matches = match_properties(lead, list(candidates), limit=6)

    return {
        'lead': _lead_base(lead),
        'agent': {'id': lead.assigned_agent.id, 'full_name': lead.assigned_agent.full_name} if lead.assigned_agent else None,
        'preferred_locations': [{'id': x.id, 'name_ar': x.name_ar, 'name_en': x.name_en} for x in locations],
        'score': {'score': score.score, 'temperature': score.temperature.value, 'reasons': score.reasons, 'recommended_next_action': score.recommended_next_action},
        'activities': [{'id': x.id, 'type': x.activity_type, 'summary': x.summary, 'property_id': x.property_id, 'occurred_at': x.occurred_at} for x in activities],
        'notes': [{'id': x.id, 'content': x.content, 'agent_id': x.agent_id, 'created_at': x.created_at} for x in notes],
        'tasks': [{'id': x.id, 'type': x.task_type, 'title': x.title, 'description': x.description, 'status': x.status, 'due_at': x.due_at} for x in tasks],
        'viewings': [{'id': x.id, 'property_id': x.property_id, 'property_title': x.property.title if x.property else None, 'status': x.status, 'scheduled_at': x.scheduled_at, 'feedback': x.feedback} for x in viewings],
        'deals': [{'id': x.id, 'property_id': x.property_id, 'property_title': x.property.title if x.property else None, 'stage': x.stage, 'agreed_price_egp': x.agreed_price_egp, 'commission_egp': x.commission_egp, 'updated_at': x.updated_at} for x in deals],
        'conversations': [{'id': x.id, 'channel': x.channel, 'messages': len(x.messages), 'last_message': x.messages[-1].content[:180] if x.messages else None, 'created_at': x.created_at} for x in conversations],
        'property_matches': [{'score': m.score, 'reasons': m.reasons, 'property': _property_base(m.property)} for m in matches],
    }


@router.get('/properties/{property_id}')
def property_workspace(property_id: int, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)):
    prop = db.scalar(select(Property).options(joinedload(Property.location)).where(
        Property.id == property_id, Property.organization_id == user.organization_id
    ))
    if prop is None:
        raise HTTPException(404, 'Property not found')

    media = db.scalars(select(MediaAsset).where(
        MediaAsset.organization_id == user.organization_id, MediaAsset.property_id == property_id
    ).order_by(MediaAsset.created_at.desc())).all()
    viewings = db.scalars(select(Viewing).options(joinedload(Viewing.lead)).where(
        Viewing.organization_id == user.organization_id, Viewing.property_id == property_id
    ).order_by(Viewing.scheduled_at.desc()).limit(100)).unique().all()
    deals = db.scalars(select(Deal).options(joinedload(Deal.lead)).where(
        Deal.organization_id == user.organization_id, Deal.property_id == property_id
    ).order_by(Deal.updated_at.desc()).limit(100)).unique().all()

    # Inverse match: score the property against leads visible to this user.
    lead_stmt = select(Lead).where(Lead.organization_id == user.organization_id)
    if user.role == 'agent':
        lead_stmt = lead_stmt.where(Lead.assigned_agent_id == user.agent_id)
    leads = db.scalars(lead_stmt).all()
    lead_matches = []
    for lead in leads:
        result = match_properties(lead, [prop], limit=1)
        if result:
            lead_matches.append({'score': result[0].score, 'reasons': result[0].reasons, 'lead': _lead_base(lead)})
    lead_matches.sort(key=lambda x: x['score'], reverse=True)

    completeness_fields = {
        'description': bool(prop.description and len(prop.description.strip()) >= 40),
        'price': prop.price_egp > 0,
        'location': prop.location_id is not None,
        'specifications': prop.area_sqm > 0 and prop.bedrooms >= 0 and prop.bathrooms >= 0,
        'media': len(media) >= 3,
    }
    completeness = round(sum(1 for ok in completeness_fields.values() if ok) / len(completeness_fields) * 100)

    return {
        'property': _property_base(prop),
        'completeness': {'score': completeness, 'checks': completeness_fields},
        'media': [{'id': x.id, 'filename': x.filename, 'mime_type': x.mime_type, 'kind': x.kind, 'metadata': x.metadata_json, 'created_at': x.created_at} for x in media],
        'viewings': [{'id': x.id, 'lead_id': x.lead_id, 'lead_name': x.lead.name if x.lead else None, 'status': x.status, 'scheduled_at': x.scheduled_at, 'feedback': x.feedback} for x in viewings],
        'deals': [{'id': x.id, 'lead_id': x.lead_id, 'lead_name': x.lead.name if x.lead else None, 'stage': x.stage, 'agreed_price_egp': x.agreed_price_egp, 'commission_egp': x.commission_egp} for x in deals],
        'matching_leads': lead_matches[:10],
    }
