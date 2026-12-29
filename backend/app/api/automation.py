from __future__ import annotations
from datetime import UTC, datetime
import hashlib, json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import AuthUser, get_current_user, require_roles
from app.db.database import get_db
from app.models.automation import AutomationRule, AutomationRun
from app.models.lead import Lead
from app.models.task import Task
from app.models.enums import LeadTemperature, TaskStatus, TaskType
from app.services.entitlements import enforce_limit, require_feature

router=APIRouter(prefix='/api/automations',tags=['automations'])
ALLOWED_TRIGGERS={'hot_lead_uncontacted','overdue_followup','lead_status_changed','property_price_changed','property_availability_changed','viewing_completed','deal_stage_changed','campaign_threshold'}
ALLOWED_ACTIONS={'create_task','notify_manager','notify_agent','add_tag','generate_followup_draft','generate_ai_recommendation'}

class RuleCreate(BaseModel):
    name:str=Field(min_length=2,max_length=180)
    trigger:str
    conditions:dict=Field(default_factory=dict)
    actions:list[dict]=Field(default_factory=list,min_length=1,max_length=10)

class RuleUpdate(BaseModel):
    name:str|None=None
    is_active:bool|None=None
    conditions:dict|None=None
    actions:list[dict]|None=None

def validate_rule(trigger:str,actions:list[dict]):
    if trigger not in ALLOWED_TRIGGERS: raise HTTPException(422,'Unsupported automation trigger')
    bad=[a.get('type') for a in actions if a.get('type') not in ALLOWED_ACTIONS]
    if bad: raise HTTPException(422,f'Unsupported automation action: {bad[0]}')

@router.get('')
def list_rules(db:Session=Depends(get_db),user:AuthUser=Depends(get_current_user)):
    rows=db.scalars(select(AutomationRule).where(AutomationRule.organization_id==user.organization_id).order_by(AutomationRule.updated_at.desc())).all()
    return [{'id':r.id,'name':r.name,'trigger':r.trigger,'conditions':r.conditions_json,'actions':r.actions_json,'is_active':r.is_active,'updated_at':r.updated_at} for r in rows]

@router.post('',status_code=201)
def create_rule(payload:RuleCreate,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin','manager'))):
    require_feature(db, user.organization_id, "automation")
    enforce_limit(db, user.organization_id, "automations", AutomationRule)
    validate_rule(payload.trigger,payload.actions)
    r=AutomationRule(organization_id=user.organization_id,name=payload.name,trigger=payload.trigger,conditions_json=payload.conditions,actions_json=payload.actions,created_by_user_id=user.id)
    db.add(r);db.commit();db.refresh(r);return {'id':r.id,'name':r.name,'is_active':r.is_active}

@router.patch('/{rule_id}')
def update_rule(rule_id:int,payload:RuleUpdate,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin','manager'))):
    r=db.scalar(select(AutomationRule).where(AutomationRule.id==rule_id,AutomationRule.organization_id==user.organization_id))
    if not r: raise HTTPException(404,'Automation rule not found')
    updates=payload.model_dump(exclude_unset=True)
    if 'actions' in updates: validate_rule(r.trigger,updates['actions']); r.actions_json=updates.pop('actions')
    if 'conditions' in updates: r.conditions_json=updates.pop('conditions')
    for k,v in updates.items(): setattr(r,k,v)
    db.commit();return {'id':r.id,'is_active':r.is_active}

@router.delete('/{rule_id}',status_code=204)
def delete_rule(rule_id:int,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin'))):
    r=db.scalar(select(AutomationRule).where(AutomationRule.id==rule_id,AutomationRule.organization_id==user.organization_id))
    if not r: raise HTTPException(404,'Automation rule not found')
    db.delete(r);db.commit()

def _matches(rule:AutomationRule,db:Session,org_id:int)->list[tuple[str,int]]:
    c=rule.conditions_json or {}
    if rule.trigger=='hot_lead_uncontacted':
        hours=int(c.get('hours_since_contact',24)); cutoff=datetime.now(UTC).timestamp()-hours*3600
        leads=db.scalars(select(Lead).where(Lead.organization_id==org_id,Lead.lead_temperature==LeadTemperature.HOT.value)).all()
        return [('lead',l.id) for l in leads if l.last_contact_at is None or l.last_contact_at.timestamp()<cutoff]
    if rule.trigger=='overdue_followup':
        rows=db.scalars(select(Task).where(Task.organization_id==org_id,Task.due_at<datetime.now(UTC),Task.status.in_([TaskStatus.PENDING.value,TaskStatus.OVERDUE.value]))).all()
        return [('task',x.id) for x in rows]
    return []

@router.post('/{rule_id}/run')
def run_rule(rule_id:int,db:Session=Depends(get_db),user:AuthUser=Depends(require_roles('admin','manager'))):
    require_feature(db, user.organization_id, "automation")
    r=db.scalar(select(AutomationRule).where(AutomationRule.id==rule_id,AutomationRule.organization_id==user.organization_id))
    if not r: raise HTTPException(404,'Automation rule not found')
    if not r.is_active: raise HTTPException(409,'Automation rule is disabled')
    matches=_matches(r,db,user.organization_id); created=[]; skipped=0; failed=0
    day=datetime.now(UTC).strftime('%Y-%m-%d')
    for entity_type,entity_id in matches[:250]:
        raw=f'{user.organization_id}:{r.id}:{entity_type}:{entity_id}:{day}'
        key=hashlib.sha256(raw.encode()).hexdigest()
        if db.scalar(select(AutomationRun.id).where(AutomationRun.organization_id==user.organization_id,AutomationRun.idempotency_key==key)):
            skipped+=1; continue
        result={'actions':[]}
        try:
            with db.begin_nested():
                entity = db.get(Lead, entity_id) if entity_type == 'lead' else db.get(Task, entity_id)
                if entity is None: raise ValueError('trigger entity no longer exists')
                for action in r.actions_json:
                    typ=action.get('type')
                    if typ == 'create_task':
                        if entity_type != 'lead':
                            result['actions'].append({'type':typ,'status':'skipped','reason':'create_task requires a lead trigger'}); continue
                        agent_id=entity.assigned_agent_id
                        if agent_id is None: raise ValueError('Lead has no assigned agent for create_task action')
                        title=str(action.get('title') or r.name)[:200]
                        task=Task(organization_id=user.organization_id,lead_id=entity.id,agent_id=agent_id,task_type=TaskType.FOLLOW_UP_CALL.value,title=title,description=str(action.get('description') or 'Created by automation rule')[:2000],due_at=datetime.now(UTC),status=TaskStatus.PENDING.value,is_demo=False)
                        db.add(task); db.flush()
                        result['actions'].append({'type':typ,'status':'executed','task_id':task.id})
                    elif typ in {'notify_manager','notify_agent','generate_followup_draft','generate_ai_recommendation'}:
                        result['actions'].append({'type':typ,'status':'pending_external','reason':'Requires configured notification/AI worker'})
                    elif typ == 'add_tag':
                        result['actions'].append({'type':typ,'status':'skipped','reason':'Lead tags are not part of the current data model'})
                    else:
                        result['actions'].append({'type':typ,'status':'rejected'})
                run_status='completed' if all(a['status'] in {'executed','skipped'} for a in result['actions']) else 'completed_with_pending_actions'
                run=AutomationRun(organization_id=user.organization_id,rule_id=r.id,entity_type=entity_type,entity_id=entity_id,idempotency_key=key,status=run_status,result_json=result)
                db.add(run); db.flush()
            created.append({'entity_type':entity_type,'entity_id':entity_id,'status':run_status,'result':result})
        except Exception as exc:
            failed+=1
            run=AutomationRun(organization_id=user.organization_id,rule_id=r.id,entity_type=entity_type,entity_id=entity_id,idempotency_key=key,status='failed',error_message=str(exc)[:1000],result_json={'actions':[]})
            db.add(run)
    db.commit()
    return {'rule_id':r.id,'matched':len(matches),'created_runs':len(created),'skipped_idempotent':skipped,'failed_runs':failed,'runs':created[:50]}

@router.get('/runs/recent')
def recent_runs(db:Session=Depends(get_db),user:AuthUser=Depends(get_current_user)):
    rows=db.scalars(select(AutomationRun).where(AutomationRun.organization_id==user.organization_id).order_by(AutomationRun.created_at.desc()).limit(100)).all()
    return [{'id':x.id,'rule_id':x.rule_id,'entity_type':x.entity_type,'entity_id':x.entity_id,'status':x.status,'result':x.result_json,'created_at':x.created_at} for x in rows]
