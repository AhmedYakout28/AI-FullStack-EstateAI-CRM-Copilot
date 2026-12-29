from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import AuthUser, create_access_token, clear_auth_cookie, get_current_user, set_auth_cookie, verify_password, hash_password
from app.db.database import get_db
from app.core.rate_limit import login_limiter, register_limiter
from app.models.user import User
from app.models.agent import Agent
from app.models.organization import Organization
from app.schemas.auth import LoginRequest, TokenResponse, UserOut, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])



def _slugify(value: str) -> str:
    import re
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return (slug[:72] or "company")


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, response: Response, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    ip = request.client.host if request.client else "unknown"
    if not register_limiter.allow(f"ip:{ip}") or not register_limiter.allow(f"email:{payload.email.strip().lower()}"):
        raise HTTPException(status_code=429, detail="Too many registration attempts. Please try again later.")
    email = payload.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    base = _slugify(payload.organization_name)
    slug = base
    for i in range(2, 1000):
        if db.scalar(select(Organization.id).where(Organization.slug == slug)) is None:
            break
        slug = f"{base}-{i}"
    else:
        raise HTTPException(status_code=409, detail="Could not allocate a unique organization slug")
    org = Organization(name=payload.organization_name.strip(), slug=slug, is_active=True)
    db.add(org); db.flush()
    user = User(organization_id=org.id, email=email, password_hash=hash_password(payload.password), full_name=payload.full_name.strip(), role="admin", is_active=True, is_demo=False)
    db.add(user); db.commit(); db.refresh(user)
    settings = get_settings()
    auth_user = AuthUser(user.id, user.organization_id, user.email, user.full_name, user.role, user.agent_id, user.session_version)
    token = create_access_token(auth_user, settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    set_auth_cookie(response, token, settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    return TokenResponse(access_token=None, expires_in=settings.ACCESS_TOKEN_EXPIRE_SECONDS, user=UserOut.model_validate(user))

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    ip = request.client.host if request.client else "unknown"
    if not login_limiter.allow(f"ip:{ip}") or not login_limiter.allow(f"account:{payload.email.strip().lower()}"):
        raise HTTPException(status_code=429, detail="Too many login attempts. Please try again later.")
    user = db.scalar(select(User).where(User.email == payload.email.lower(), User.is_active.is_(True)))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="البريد الإلكتروني أو كلمة المرور غير صحيحة")
    auth_user = AuthUser(user.id, user.organization_id, user.email, user.full_name, user.role, user.agent_id, user.session_version)
    settings = get_settings()
    token = create_access_token(auth_user, settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    set_auth_cookie(response, token, settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    # Browser clients use the HttpOnly cookie. The token is intentionally not returned
    # in JSON so XSS cannot trivially exfiltrate a fresh bearer credential.
    return TokenResponse(
        access_token=None,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_SECONDS,
        user=UserOut.model_validate(user),
    )

@router.post("/logout", status_code=204)
def logout(response: Response, current: AuthUser = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    # Revoke the server-side session as well as clearing the browser cookie.
    user = db.scalar(select(User).where(User.id == current.id))
    if user is not None:
        user.session_version += 1
        db.commit()
    clear_auth_cookie(response)


@router.get("/me", response_model=UserOut)
def me(current: AuthUser = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    user = db.scalar(select(User).where(User.id == current.id))
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="User is inactive or no longer exists")
    if user.session_version != current.session_version:
        raise HTTPException(status_code=401, detail="Session has been revoked")
    if user.organization_id != current.organization_id:
        raise HTTPException(status_code=401, detail="Session organization is no longer valid")
    if user.agent_id is not None:
        agent = db.scalar(select(Agent).where(Agent.id == user.agent_id))
        if agent is None or agent.organization_id != user.organization_id:
            raise HTTPException(status_code=403, detail="User-agent organization mismatch")
    return UserOut.model_validate(user)
