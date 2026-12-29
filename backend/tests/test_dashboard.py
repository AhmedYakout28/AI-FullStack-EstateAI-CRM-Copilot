"""اختبارات endpoint ملخص الداشبورد — تفترض بيانات ديمو مزروعة بالفعل (python -m app.seed)."""

from __future__ import annotations

from app.main import app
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


def test_dashboard_summary_shape_and_types():
    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    data = response.json()

    stats = data["stats"]
    for key in (
        "total_leads",
        "hot_leads",
        "active_properties",
        "viewings_this_week",
        "total_deals",
        "overdue_followups",
    ):
        assert isinstance(stats[key], int)
    assert isinstance(stats["conversion_rate_percent"], int | float)
    assert 0 <= stats["conversion_rate_percent"] <= 100

    assert stats["total_leads"] == 200
    assert stats["hot_leads"] <= stats["total_leads"]


def test_lead_distribution_covers_all_eight_pipeline_stages():
    response = client.get("/api/dashboard/summary")
    buckets = response.json()["lead_distribution_by_status"]
    assert len(buckets) == 8
    assert sum(b["count"] for b in buckets) == 200


def test_property_distribution_sums_to_total_properties():
    response = client.get("/api/dashboard/summary")
    buckets = response.json()["property_distribution_by_location"]
    assert len(buckets) > 0
    assert sum(b["count"] for b in buckets) == 500


def test_budget_distribution_has_four_buckets_and_covers_all_leads():
    response = client.get("/api/dashboard/summary")
    buckets = response.json()["budget_distribution"]
    assert len(buckets) == 4
    assert sum(b["count"] for b in buckets) == 200


def test_top_agents_sorted_by_won_deals_desc():
    response = client.get("/api/dashboard/summary")
    rows = response.json()["top_agents"]
    won_counts = [r["won_deals"] for r in rows]
    assert won_counts == sorted(won_counts, reverse=True)


def test_recent_activities_are_ordered_most_recent_first():
    response = client.get("/api/dashboard/summary")
    rows = response.json()["recent_activities"]
    assert len(rows) <= 10
    timestamps = [r["occurred_at"] for r in rows]
    assert timestamps == sorted(timestamps, reverse=True)
