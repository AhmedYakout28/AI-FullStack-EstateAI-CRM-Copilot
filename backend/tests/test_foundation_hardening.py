from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.main import app
from app.models.organization import Organization
from app.models.user import User
from app.models.audit_log import AuditLog


def _make_user(role: str = "admin") -> tuple[Organization, User]:
    suffix = uuid4().hex[:10]
    db = SessionLocal()
    org = Organization(name=f"Hardening {suffix}", slug=f"hardening-{suffix}")
    db.add(org)
    db.flush()
    user = User(
        organization_id=org.id,
        email=f"owner-{suffix}@example.test",
        password_hash=hash_password("StrongPass!123"),
        full_name="Hardening Owner",
        role=role,
        is_active=True,
        is_demo=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.refresh(org)
    db.close()
    return org, user


def test_logout_revokes_existing_session() -> None:
    org, user = _make_user()
    client = TestClient(app)
    login = client.post("/api/auth/login", json={"email": user.email, "password": "StrongPass!123"})
    assert login.status_code == 200
    assert client.get("/api/auth/me").status_code == 200

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    db = SessionLocal()
    stored = db.scalar(select(User).where(User.id == user.id))
    assert stored is not None and stored.session_version == 2
    db.delete(stored)
    db.delete(db.scalar(select(Organization).where(Organization.id == org.id)))
    db.commit()
    db.close()


def test_audit_hook_records_request_id_without_name_error() -> None:
    org, user = _make_user()
    client = TestClient(app)
    login = client.post("/api/auth/login", json={"email": user.email, "password": "StrongPass!123"})
    assert login.status_code == 200

    response = client.post(
        "/api/leads",
        json={
            "name": "Audit Test Lead",
            "phone": "+20-DEMO-AUDIT-1",
            "source": "website",
            "budget_min_egp": 1_000_000,
            "budget_max_egp": 2_000_000,
        },
        headers={"X-Request-ID": "audit-test-123"},
    )
    assert response.status_code == 201, response.text

    db = SessionLocal()
    entry = db.scalar(
        select(AuditLog).where(
            AuditLog.organization_id == org.id,
            AuditLog.request_id == "audit-test-123",
        )
    )
    assert entry is not None
    stored = db.scalar(select(Organization).where(Organization.id == org.id))
    assert stored is not None
    db.delete(stored)
    db.commit()
    db.close()
