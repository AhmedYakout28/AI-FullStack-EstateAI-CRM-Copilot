"""
اختبارات API فعلية (TestClient + Postgres حقيقي). تفترض أن بيانات الديمو مزروعة
بالفعل (python -m app.seed) لأن أغلبها بيتحقق من فلاتر على بيانات موجودة، لكن
اختبارات الإنشاء/التعديل/الحذف بتاخد بياناتها الخاصة عشان متعتمدش على نتائج الـ seed.
"""

from __future__ import annotations

import pytest
from app.db.database import SessionLocal
from app.main import app
from app.models import Agent, Location
from fastapi.testclient import TestClient

client = TestClient(app)


def _login_client() -> None:
    from app.core.config import get_settings
    settings = get_settings()
    response = client.post(
        "/api/auth/login",
        json={"email": settings.DEMO_ADMIN_EMAIL, "password": settings.DEMO_ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text


_login_client()


@pytest.fixture(scope="module")
def seeded_ids() -> dict:
    """يجيب أول location_id وagent_id موجودين فعليًا — لازم يبقى فيه seed مُشغَّل قبلها."""
    db = SessionLocal()
    try:
        location = db.query(Location).filter(Location.level == "neighborhood").first()
        agent = db.query(Agent).first()
        assert location is not None, "شغّل python -m app.seed الأول قبل اختبارات الـ API"
        assert agent is not None, "شغّل python -m app.seed الأول قبل اختبارات الـ API"
        return {"location_id": location.id, "agent_id": agent.id}
    finally:
        db.close()


# --------------------------------------------------------------------------
# Leads
# --------------------------------------------------------------------------


def test_list_leads_pagination():
    res = client.get("/api/leads", params={"page": 1, "page_size": 5})
    assert res.status_code == 200
    body = res.json()
    assert body["page"] == 1
    assert body["page_size"] == 5
    assert len(body["items"]) <= 5
    assert body["total"] >= len(body["items"])


def test_list_leads_filter_by_status():
    res = client.get("/api/leads", params={"status": "closed_won", "page_size": 100})
    assert res.status_code == 200
    body = res.json()
    assert all(item["status"] == "closed_won" for item in body["items"])


def test_list_leads_overdue_only():
    res = client.get("/api/leads", params={"overdue_only": True, "page_size": 100})
    assert res.status_code == 200
    body = res.json()
    assert all(item["next_follow_up_at"] is not None for item in body["items"])


def test_create_lead_rejects_invalid_budget():
    res = client.post(
        "/api/leads",
        json={
            "name": "Invalid Budget Lead",
            "phone": "+20-DEMO-7000",
            "source": "website",
            "budget_min_egp": 5_000_000,
            "budget_max_egp": 1_000_000,
        },
    )
    assert res.status_code == 422


def test_create_get_update_delete_lead_lifecycle():
    create_res = client.post(
        "/api/leads",
        json={
            "name": "API Test Lead",
            "phone": "+20-DEMO-7001",
            "email": "demo.apitest1@example.com",
            "source": "website",
            "budget_min_egp": 2_000_000,
            "budget_max_egp": 4_000_000,
        },
    )
    assert create_res.status_code == 201
    lead = create_res.json()
    assert lead["status"] == "new"
    assert lead["is_demo"] is False

    lead_id = lead["id"]

    get_res = client.get(f"/api/leads/{lead_id}")
    assert get_res.status_code == 200

    patch_res = client.patch(f"/api/leads/{lead_id}", json={"status": "contacted"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "contacted"

    delete_res = client.delete(f"/api/leads/{lead_id}")
    assert delete_res.status_code == 204

    confirm_res = client.get(f"/api/leads/{lead_id}")
    assert confirm_res.status_code == 404


def test_get_nonexistent_lead_returns_404():
    res = client.get("/api/leads/999999999")
    assert res.status_code == 404


# --------------------------------------------------------------------------
# Properties
# --------------------------------------------------------------------------


def test_list_properties_price_and_bedroom_filters():
    res = client.get(
        "/api/properties",
        params={"min_price": 1_000_000, "max_price": 5_000_000, "min_bedrooms": 2},
    )
    assert res.status_code == 200
    body = res.json()
    for item in body["items"]:
        assert 1_000_000 <= item["price_egp"] <= 5_000_000
        assert item["bedrooms"] >= 2


def test_create_property_rejects_floor_above_total_floors(seeded_ids):
    res = client.post(
        "/api/properties",
        json={
            "title": "Invalid Floor Property",
            "location_id": seeded_ids["location_id"],
            "price_egp": 3_000_000,
            "area_sqm": 120,
            "bedrooms": 3,
            "bathrooms": 2,
            "floor": 10,
            "total_floors": 5,
        },
    )
    assert res.status_code == 422


def test_create_update_delete_property_lifecycle(seeded_ids):
    create_res = client.post(
        "/api/properties",
        json={
            "title": "API Test Property",
            "location_id": seeded_ids["location_id"],
            "price_egp": 3_500_000,
            "area_sqm": 130,
            "bedrooms": 3,
            "bathrooms": 2,
            "floor": 2,
            "total_floors": 6,
        },
    )
    assert create_res.status_code == 201
    prop = create_res.json()
    assert prop["is_demo"] is False
    prop_id = prop["id"]

    patch_res = client.patch(f"/api/properties/{prop_id}", json={"price_egp": 3_600_000})
    assert patch_res.status_code == 200
    assert patch_res.json()["price_egp"] == 3_600_000

    delete_res = client.delete(f"/api/properties/{prop_id}")
    assert delete_res.status_code == 204


# --------------------------------------------------------------------------
# Tasks
# --------------------------------------------------------------------------


def test_create_task_and_mark_done(seeded_ids):
    lead_res = client.get("/api/leads", params={"page_size": 1})
    lead_id = lead_res.json()["items"][0]["id"]

    create_res = client.post(
        "/api/tasks",
        json={
            "lead_id": lead_id,
            "agent_id": seeded_ids["agent_id"],
            "task_type": "follow_up_call",
            "title": "اختبار مهمة",
            "due_at": "2026-12-01T10:00:00Z",
        },
    )
    assert create_res.status_code == 201
    task = create_res.json()
    assert task["status"] == "pending"

    patch_res = client.patch(f"/api/tasks/{task['id']}", json={"status": "done"})
    assert patch_res.status_code == 200
    body = patch_res.json()
    assert body["status"] == "done"
    assert body["completed_at"] is not None


def test_list_tasks_overdue_only():
    res = client.get("/api/tasks", params={"overdue_only": True, "page_size": 100})
    assert res.status_code == 200


# --------------------------------------------------------------------------
# Pipeline / Locations / Agents
# --------------------------------------------------------------------------


def test_pipeline_stage_totals_match_lead_counts():
    pipeline_res = client.get("/api/pipeline")
    assert pipeline_res.status_code == 200
    pipeline = pipeline_res.json()

    leads_res = client.get("/api/leads", params={"page_size": 1})
    total_leads = leads_res.json()["total"]

    assert pipeline["total_leads"] == total_leads
    assert sum(s["leads_count"] for s in pipeline["stages"]) == total_leads


def test_list_locations_returns_alexandria_hierarchy():
    res = client.get("/api/locations")
    assert res.status_code == 200
    locations = res.json()
    assert any(loc["level"] == "zone" for loc in locations)
    assert any(loc["level"] == "neighborhood" for loc in locations)


def test_list_agents_and_performance(seeded_ids):
    res = client.get("/api/agents")
    assert res.status_code == 200
    assert len(res.json()) >= 1

    perf_res = client.get(f"/api/agents/{seeded_ids['agent_id']}/performance")
    assert perf_res.status_code == 200
    perf = perf_res.json()
    assert "conversion_rate_percent" in perf
    assert perf["won_deals"] + perf["lost_deals"] <= perf["total_deals"]


def test_get_nonexistent_agent_returns_404():
    res = client.get("/api/agents/999999999")
    assert res.status_code == 404
