from __future__ import annotations
from datetime import UTC, datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import AuthUser, get_current_user, require_roles
from app.db.database import get_db
from app.models.deal import Deal
from app.models.enums import DealStage
from app.models.lead import Lead
from app.models.property import Property
from app.models.agent import Agent
from app.schemas.deal import DealOut

router=APIRouter(prefix='/api/deals',tags=['deals'])

_ALLOWED={DealStage.NEGOTIATION.value,DealStage.RESERVATION.value,DealStage.CONTRACT.value,DealStage.CLOSED_WON.value,DealStage.CLOSED_LOST.value}
_TRANSITIONS={
 DealStage.NEGOTIATION.value:{DealStage.RESERVATION.value,DealStage.CONTRACT.value,DealStage.CLOSED_LOST.value},
 DealStage.RESERVATION.value:{DealStage.CONTRACT.value,DealStage.CLOSED_LOST.value},
 DealStage.CONTRACT.value:{DealStage.CLOSED_WON.value,DealStage.CLOSED_LOST.value},
 DealStage.CLOSED_WON.value:set(), DealStage.CLOSED_LOST.value:set(),
}
class DealCreate(BaseModel):
    lead_id:int
    property_id:int
    agent_id:int
    stage:DealStage=DealStage.NEGOTIATION
    agreed_price_egp:int|None=Field(default=None,gt=0)
    commission_egp:int|None=Field(default=None,ge=0)
    lost_reason:str|None=Field(default=None,max_length=1000)
class DealUpdate(BaseModel):
    stage:DealStage|None=None
    agreed_price_egp:int|None=Field(default=None,gt=0)
    commission_egp:int|None=Field(default=None,ge=0)
    lost_reason:str|None=Field(default=None,max_length=1000)

def _refs(db,org,lead_id,property_id,agent_id):
    lead=db.scalar(select(Lead).where(Lead.id==lead_id,Lead.organization_id==org))
    prop=db.scalar(select(Property).where(Property.id==property_id,Property.organization_id==org))
    agent=db.scalar(select(Agent).where(Agent.id==agent_id,Agent.organization_id==org))
    if not lead: raise HTTPException(422,'lead_id does not reference a lead in this organization')
    if not prop: raise HTTPException(422,'property_id does not reference a property in this organization')
    if not agent: raise HTTPException(422,'agent_id does not reference an agent in this organization')
    return lead,prop,agent

def _validate_business(stage, price, commission, lost_reason):
    if stage==DealStage.CLOSED_WON.value and not price: raise HTTPException(422,'Closed-won deals require agreed_price_egp')
    if stage==DealStage.CLOSED_LOST.value and not (lost_reason and lost_reason.strip()): raise HTTPException(422,'Closed-lost deals require lost_reason')
    if price is not None and commission is not None and commission > price: raise HTTPException(422,'commission_egp cannot exceed agreed_price_egp')

@router.get('',response_model=list[DealOut])
def list_deals(db:Session=Depends(get_db),user:AuthUser=Depends(get_current_user),stage:DealStage|None=None,limit:int=Query(50,ge=1,le=200)):
    stmt=select(Deal).where(Deal.organization_id==user.organization_id)
    if user.role=='agent': stmt=stmt.where(Deal.agent_id==user.agent_id)
    if stage: stmt=stmt.where(Deal.stage==stage.value)
    return list(db.scalars(stmt.order_by(Deal.updated_at.desc()).limit(limit)).all())

@router.get('/{deal_id}',response_model=DealOut)
def get_deal(deal_id:int,db:Session=Depends(get_db),user:AuthUser=Depends(get_current_user)):
    d=db.scalar(select(Deal).where(Deal.id==deal_id,Deal.organization_id==user.organization_id))
    if not d: raise HTTPException(404,'Deal not found')
    if user.role=='agent' and d.agent_id!=user.agent_id: raise HTTPException(403,'Deal is assigned to another agent')
    return d

@router.post('',response_model=DealOut,status_code=201)
def create_deal(payload:DealCreate,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin','manager'))):
    lead,prop,agent=_refs(db,user.organization_id,payload.lead_id,payload.property_id,payload.agent_id)
    _validate_business(payload.stage.value,payload.agreed_price_egp,payload.commission_egp,payload.lost_reason)
    d=Deal(organization_id=user.organization_id,lead_id=lead.id,property_id=prop.id,agent_id=agent.id,stage=payload.stage.value,agreed_price_egp=payload.agreed_price_egp,commission_egp=payload.commission_egp,lost_reason=payload.lost_reason,is_demo=False)
    if d.stage in {DealStage.CLOSED_WON.value,DealStage.CLOSED_LOST.value}: d.closed_at=datetime.now(UTC)
    db.add(d);db.commit();db.refresh(d);return d

@router.patch('/{deal_id}',response_model=DealOut)
def update_deal(deal_id:int,payload:DealUpdate,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin','manager'))):
    d=db.scalar(select(Deal).where(Deal.id==deal_id,Deal.organization_id==user.organization_id))
    if not d: raise HTTPException(404,'Deal not found')
    updates=payload.model_dump(exclude_unset=True)
    new_stage=updates.get('stage',d.stage)
    new_stage=new_stage.value if isinstance(new_stage,DealStage) else new_stage
    if new_stage!=d.stage and new_stage not in _TRANSITIONS.get(d.stage,set()): raise HTTPException(409,f'Invalid deal stage transition: {d.stage} -> {new_stage}')
    price=updates.get('agreed_price_egp',d.agreed_price_egp); commission=updates.get('commission_egp',d.commission_egp); lost=updates.get('lost_reason',d.lost_reason)
    _validate_business(new_stage,price,commission,lost)
    updates['stage']=new_stage
    if new_stage in {DealStage.CLOSED_WON.value,DealStage.CLOSED_LOST.value} and d.closed_at is None: d.closed_at=datetime.now(UTC)
    for k,v in updates.items(): setattr(d,k,v)
    db.commit();db.refresh(d);return d
