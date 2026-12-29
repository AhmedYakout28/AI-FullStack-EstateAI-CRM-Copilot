from __future__ import annotations
from datetime import UTC, datetime, timedelta
import hashlib, secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.core.security import AuthUser, get_current_user, hash_password, require_roles, set_auth_cookie, create_access_token
from app.core.config import get_settings
from app.db.database import get_db
from app.models.agent import Agent
from app.models.onboarding import OrganizationInvitation, PasswordResetToken
from app.models.user import User
from app.schemas.onboarding import InvitationCreate, InvitationOut, AcceptInvitation, ForgotPasswordRequest, ResetPasswordRequest
from app.services.entitlements import enforce_limit

router = APIRouter(prefix='/api/onboarding', tags=['onboarding'])

def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def _new_token() -> str:
    return secrets.token_urlsafe(32)

@router.get('/invitations', response_model=list[InvitationOut])
def list_invitations(db: Session = Depends(get_db), user: AuthUser = Depends(require_roles('admin','manager'))):
    rows = db.scalars(select(OrganizationInvitation).where(OrganizationInvitation.organization_id == user.organization_id).order_by(OrganizationInvitation.created_at.desc()).limit(200)).all()
    return list(rows)

@router.post('/invitations', status_code=201)
def create_invitation(payload: InvitationCreate, db: Session = Depends(get_db), user: AuthUser = Depends(require_roles('admin'))):
    enforce_limit(db, user.organization_id, 'users', User)
    email = payload.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(409, 'A user with this email already exists')
    if db.scalar(select(OrganizationInvitation.id).where(OrganizationInvitation.organization_id == user.organization_id, OrganizationInvitation.email == email, OrganizationInvitation.accepted_at.is_(None), OrganizationInvitation.revoked_at.is_(None), OrganizationInvitation.expires_at > datetime.now(UTC))) is not None:
        raise HTTPException(409, 'An active invitation already exists for this email')
    if payload.agent_id is not None and db.scalar(select(Agent.id).where(Agent.id == payload.agent_id, Agent.organization_id == user.organization_id)) is None:
        raise HTTPException(422, 'agent_id does not reference an agent in this organization')
    if payload.role == 'agent' and payload.agent_id is None:
        raise HTTPException(422, 'Agent invitations must be linked to an agent')
    if payload.role != 'agent' and payload.agent_id is not None:
        raise HTTPException(422, 'Only agent invitations can be linked to an agent')
    raw = _new_token()
    inv = OrganizationInvitation(organization_id=user.organization_id,email=email,role=payload.role,agent_id=payload.agent_id,token_hash=_hash(raw),expires_at=datetime.now(UTC)+timedelta(days=3),created_by_user_id=user.id)
    db.add(inv); db.commit(); db.refresh(inv)
    result = {'invitation': InvitationOut.model_validate(inv).model_dump(), 'accepted_token': raw if get_settings().ENVIRONMENT.lower() != 'production' else None}
    return result

@router.post('/invitations/accept', status_code=201)
def accept_invitation(payload: AcceptInvitation, db: Session = Depends(get_db)):
    inv = db.scalar(select(OrganizationInvitation).where(OrganizationInvitation.token_hash == _hash(payload.token), OrganizationInvitation.accepted_at.is_(None), OrganizationInvitation.revoked_at.is_(None)))
    if inv is None or inv.expires_at <= datetime.now(UTC):
        raise HTTPException(400, 'Invitation is invalid or expired')
    if db.scalar(select(User.id).where(User.email == inv.email)) is not None:
        raise HTTPException(409, 'A user with this email already exists')
    new_user = User(organization_id=inv.organization_id,email=inv.email,password_hash=hash_password(payload.password),full_name=payload.full_name.strip(),role=inv.role,agent_id=inv.agent_id,is_active=True,is_demo=False)
    db.add(new_user); inv.accepted_at=datetime.now(UTC); db.commit(); db.refresh(new_user)
    return {'id':new_user.id,'email':new_user.email,'organization_id':new_user.organization_id,'role':new_user.role,'status':'active'}

@router.post('/invitations/{invitation_id}/revoke', status_code=204)
def revoke_invitation(invitation_id:int, db:Session=Depends(get_db), user:AuthUser=Depends(require_roles('admin'))):
    inv=db.scalar(select(OrganizationInvitation).where(OrganizationInvitation.id==invitation_id,OrganizationInvitation.organization_id==user.organization_id))
    if inv is None: raise HTTPException(404,'Invitation not found')
    if inv.accepted_at is not None: raise HTTPException(409,'Invitation has already been accepted')
    inv.revoked_at=datetime.now(UTC); db.commit()

@router.post('/password/forgot')
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email=payload.email.strip().lower()
    user=db.scalar(select(User).where(User.email==email,User.is_active.is_(True)))
    # Always return the same public response to avoid account enumeration.
    result={'message':'If the account exists, a password reset link has been issued.'}
    if user is None: return result
    db.execute(update(PasswordResetToken).where(PasswordResetToken.user_id==user.id,PasswordResetToken.used_at.is_(None)).values(used_at=datetime.now(UTC)))
    raw=_new_token(); db.add(PasswordResetToken(user_id=user.id,token_hash=_hash(raw),expires_at=datetime.now(UTC)+timedelta(minutes=30))); db.commit()
    if get_settings().ENVIRONMENT.lower() != 'production': result['reset_token']=raw
    return result

@router.post('/password/reset')
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token=db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash==_hash(payload.token),PasswordResetToken.used_at.is_(None)))
    if token is None or token.expires_at <= datetime.now(UTC): raise HTTPException(400,'Reset token is invalid or expired')
    user=db.get(User,token.user_id)
    if user is None or not user.is_active: raise HTTPException(400,'Account is inactive or no longer exists')
    user.password_hash=hash_password(payload.password); user.session_version += 1; token.used_at=datetime.now(UTC); db.commit()
    return {'message':'Password reset successfully. Existing sessions have been revoked.'}
