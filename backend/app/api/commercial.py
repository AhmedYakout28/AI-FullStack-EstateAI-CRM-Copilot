from __future__ import annotations
from datetime import UTC, datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.core.security import AuthUser, get_current_user, require_roles
from app.db.database import get_db
from app.models.organization import Organization
from app.models.commercial import OrganizationSettings
from app.models.user import User
from app.models.lead import Lead
from app.models.property import Property
from app.models.deal import Deal
from app.models.product_features import KnowledgeDocument, MarketingCampaign
from app.models.automation import AutomationRule
from app.services.entitlements import DEFAULT_FEATURES, PLAN_LIMITS

router=APIRouter(prefix='/api/commercial',tags=['commercial'])
class SettingsPatch(BaseModel):
    default_language:str|None=Field(default=None,pattern='^(ar|en)$')
    currency:str|None=Field(default=None,max_length=10)
    timezone:str|None=Field(default=None,max_length=60)
    logo_url:str|None=Field(default=None,max_length=500)
class PlanPatch(BaseModel): plan:str=Field(pattern='^(trial|starter|professional|enterprise)$')
class FeaturesPatch(BaseModel): features:dict[str,bool]

def get_or_create(db:Session,org_id:int):
    row=db.get(OrganizationSettings,org_id)
    if row is not None:
        return row
    values={
        'organization_id': org_id,
        'plan': 'trial',
        'trial_ends_at': datetime.now(UTC)+timedelta(days=14),
        'features_json': DEFAULT_FEATURES.copy(),
        'limits_json': PLAN_LIMITS['trial'].copy(),
    }
    db.execute(pg_insert(OrganizationSettings).values(**values).on_conflict_do_nothing(index_elements=['organization_id']))
    db.flush()
    return db.get(OrganizationSettings,org_id)

@router.get('/organization')
def org_settings(db:Session=Depends(get_db),user:AuthUser=Depends(get_current_user)):
    org=db.get(Organization,user.organization_id);s=get_or_create(db,user.organization_id)
    return {'organization':{'id':org.id,'name':org.name,'slug':org.slug},'settings':{'default_language':s.default_language,'currency':s.currency,'timezone':s.timezone,'logo_url':s.logo_url,'plan':s.plan,'trial_ends_at':s.trial_ends_at,'features':s.features_json,'limits':s.limits_json}}

@router.patch('/organization')
def patch_settings(payload:SettingsPatch,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin'))):
    s=get_or_create(db,user.organization_id)
    for k,v in payload.model_dump(exclude_unset=True).items(): setattr(s,k,v)
    db.commit();return {'updated':True}

@router.patch('/plan')
def patch_plan(payload:PlanPatch,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin'))):
    # Customer admins must not be able to self-upgrade/downgrade paid entitlements.
    # A billing/admin integration can call a dedicated internal service later.
    raise HTTPException(status_code=409, detail='Plan changes are controlled by subscription state; billing is not connected yet.')

@router.patch('/features')
def patch_features(payload:FeaturesPatch,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin'))):
    unknown=set(payload.features)-set(DEFAULT_FEATURES)
    if unknown: raise HTTPException(422,f'Unknown feature: {sorted(unknown)[0]}')
    raise HTTPException(status_code=409, detail='Feature entitlements are controlled by subscription state; billing is not connected yet.')

@router.get('/usage')
def usage(db:Session=Depends(get_db),user:AuthUser=Depends(get_current_user)):
    org=user.organization_id;s=get_or_create(db,org)
    counts={
      'users':db.scalar(select(func.count()).select_from(User).where(User.organization_id==org)) or 0,
      'leads':db.scalar(select(func.count()).select_from(Lead).where(Lead.organization_id==org)) or 0,
      'properties':db.scalar(select(func.count()).select_from(Property).where(Property.organization_id==org)) or 0,
      'knowledge_documents':db.scalar(select(func.count()).select_from(KnowledgeDocument).where(KnowledgeDocument.organization_id==org)) or 0,
      'campaigns':db.scalar(select(func.count()).select_from(MarketingCampaign).where(MarketingCampaign.organization_id==org)) or 0,
      'automations':db.scalar(select(func.count()).select_from(AutomationRule).where(AutomationRule.organization_id==org)) or 0,
    }
    return {'plan':s.plan,'usage':counts,'limits':s.limits_json}

@router.get('/export')
def export_org(db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin'))):
    org=user.organization_id
    leads=db.scalars(select(Lead).where(Lead.organization_id==org)).all();props=db.scalars(select(Property).where(Property.organization_id==org)).all();deals=db.scalars(select(Deal).where(Deal.organization_id==org)).all()
    # Explicitly scoped JSON export; secrets/password hashes are never included.
    return {'export_version':1,'generated_at':datetime.now(UTC),'organization_id':org,
      'leads':[{'id':x.id,'name':x.name,'email':x.email,'phone':x.phone,'source':x.source,'status':x.status,'budget_min_egp':x.budget_min_egp,'budget_max_egp':x.budget_max_egp} for x in leads],
      'properties':[{'id':x.id,'title':x.title,'price_egp':x.price_egp,'area_sqm':x.area_sqm,'bedrooms':x.bedrooms,'bathrooms':x.bathrooms,'availability':x.availability} for x in props],
      'deals':[{'id':x.id,'lead_id':x.lead_id,'property_id':x.property_id,'stage':x.stage,'agreed_price_egp':x.agreed_price_egp,'commission_egp':x.commission_egp} for x in deals]}
