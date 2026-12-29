"""اختبارات endpoint تحليلات إضافية (توزيع مصدر العميل/نوع النشاط/نطاق السعر)."""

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


def test_analytics_breakdown_shape():
    response = client.get("/api/analytics/breakdown")
    assert response.status_code == 200
    data = response.json()

    assert len(data["lead_source_breakdown"]) > 0
    assert len(data["activity_type_breakdown"]) > 0
    assert len(data["price_range_distribution"]) == 5


def test_lead_source_breakdown_sums_to_total_leads():
    response = client.get("/api/analytics/breakdown")
    buckets = response.json()["lead_source_breakdown"]
    assert sum(b["count"] for b in buckets) == 200


def test_price_range_distribution_sums_to_total_properties():
    response = client.get("/api/analytics/breakdown")
    buckets = response.json()["price_range_distribution"]
    assert sum(b["properties_count"] for b in buckets) == 500
