from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.main import app
from app.models.organization import Organization
from app.models.user import User


def test_admin_can_create_and_deactivate_user_with_session_revocation() -> None:
    suffix = uuid4().hex[:10]
    db = SessionLocal()
    org = Organization(name=f"Session Test {suffix}", slug=f"session-test-{suffix}")
    db.add(org)
    db.flush()
    admin = User(
        organization_id=org.id,
        email=f"admin-{suffix}@example.test",
        password_hash=hash_password("StrongPass!123"),
        full_name="Session Admin",
        role="admin",
        is_demo=False,
    )
    db.add(admin)
    db.commit()
    db.close()

    admin_client = TestClient(app)
    login = admin_client.post("/api/auth/login", json={"email": admin.email, "password": "StrongPass!123"})
    assert login.status_code == 200

    created = admin_client.post(
        "/api/users",
        json={
            "email": f"staff-{suffix}@example.test",
            "full_name": "Staff User",
            "password": "StaffPass!123",
            "role": "manager",
        },
    )
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]

    staff_client = TestClient(app)
    staff_login = staff_client.post(
        "/api/auth/login", json={"email": f"staff-{suffix}@example.test", "password": "StaffPass!123"}
    )
    assert staff_login.status_code == 200
    assert staff_client.get("/api/auth/me").status_code == 200

    deactivate = admin_client.patch(f"/api/users/{user_id}", json={"is_active": False})
    assert deactivate.status_code == 200
    assert staff_client.get("/api/auth/me").status_code == 401

    cleanup = SessionLocal()
    cleanup.query(Organization).filter(Organization.id == org.id).delete(synchronize_session=False)
    cleanup.commit()
    cleanup.close()
