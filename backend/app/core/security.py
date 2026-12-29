from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from contextvars import ContextVar
from dataclasses import dataclass

from fastapi import HTTPException, Request, Response, status

from app.core.config import get_settings

_current_user: ContextVar["AuthUser | None"] = ContextVar("current_user", default=None)
_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)

@dataclass(frozen=True)
class AuthUser:
    id: int
    organization_id: int
    email: str
    full_name: str
    role: str
    agent_id: int | None = None
    session_version: int = 1


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=64)
    return f"scrypt${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, salt_b64, digest_b64 = encoded.split("$", 2)
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode(), salt=_unb64(salt_b64), n=2**14, r=8, p=1, dklen=64)
        return hmac.compare_digest(digest, _unb64(digest_b64))
    except (ValueError, TypeError):
        return False


def create_access_token(user: AuthUser, expires_seconds: int = 60 * 60 * 12) -> str:
    settings = get_settings()
    header = {"alg": "HS256", "typ": "ESTATEAI"}
    payload = {
        "sub": str(user.id),
        "org": user.organization_id,
        "email": user.email,
        "name": user.full_name,
        "role": user.role,
        "agent_id": user.agent_id,
        "sv": user.session_version,
        "iat": int(time.time()),
        "jti": secrets.token_urlsafe(18),
        "exp": int(time.time()) + expires_seconds,
    }
    signing_input = f"{_b64(json.dumps(header, separators=(',', ':')).encode())}.{_b64(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = hmac.new(settings.SECRET_KEY.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64(signature)}"


def decode_access_token(token: str) -> AuthUser:
    settings = get_settings()
    try:
        header_b64, payload_b64, signature_b64 = token.split(".", 2)
        signing_input = f"{header_b64}.{payload_b64}"
        expected = hmac.new(settings.SECRET_KEY.encode(), signing_input.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _unb64(signature_b64)):
            raise ValueError("invalid signature")
        header = json.loads(_unb64(header_b64))
        payload = json.loads(_unb64(payload_b64))
        if header.get("alg") != "HS256" or header.get("typ") != "ESTATEAI":
            raise ValueError("invalid token header")
        if int(payload["exp"]) <= int(time.time()):
            raise ValueError("token expired")
        return AuthUser(
            id=int(payload["sub"]),
            organization_id=int(payload["org"]),
            email=str(payload["email"]),
            full_name=str(payload["name"]),
            role=str(payload["role"]),
            agent_id=int(payload["agent_id"]) if payload.get("agent_id") is not None else None,
            session_version=int(payload.get("sv", 1)),
        )
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc


def set_current_user(user: AuthUser | None):
    return _current_user.set(user)

def set_request_id(value: str | None):
    return _request_id.set(value)

def reset_request_id(token) -> None:
    _request_id.reset(token)

def get_request_id() -> str | None:
    return _request_id.get()


def reset_current_user(token) -> None:
    _current_user.reset(token)


def get_current_user() -> AuthUser:
    user = _current_user.get()
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def require_roles(*roles: str):
    """Return a FastAPI dependency that enforces one of the supplied roles.

    The previous implementation performed authentication while the route module
    was being imported, which caused application startup to fail with HTTP 401.
    Authentication must happen at request/dependency execution time instead.
    """
    def role_checker() -> AuthUser:
        user = get_current_user()
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return role_checker


AUTH_COOKIE_NAME = "estateai_session"


def extract_bearer(request: Request) -> str | None:
    value = request.headers.get("Authorization", "")
    if value.lower().startswith("bearer "):
        return value[7:].strip()
    return None


def extract_token(request: Request) -> str | None:
    return extract_bearer(request) or request.cookies.get(AUTH_COOKIE_NAME)


def authenticate_request(request: Request) -> AuthUser:
    token = extract_token(request)
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    return decode_access_token(token)


def set_auth_cookie(response: Response, token: str, max_age: int) -> None:
    settings = get_settings()
    response.set_cookie(
        AUTH_COOKIE_NAME,
        token,
        max_age=max_age,
        httponly=True,
        secure=settings.ENVIRONMENT.lower() == "production",
        samesite="lax",
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(AUTH_COOKIE_NAME, path="/")

