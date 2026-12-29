"""اختبارات endpoints المحادثات — تفترض بيانات ديمو مزروعة بالفعل."""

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


def test_list_conversations_default_page():
    response = client.get("/api/conversations")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] > 0
    assert len(data["items"]) <= data["page_size"]

    first = data["items"][0]
    assert first["lead_name"]
    assert isinstance(first["message_count"], int)
    assert first["message_count"] >= 0


def test_filter_conversations_by_lead_id():
    all_convs = client.get("/api/conversations?page_size=1").json()
    lead_id = all_convs["items"][0]["lead_id"]

    response = client.get(f"/api/conversations?lead_id={lead_id}")
    assert response.status_code == 200
    data = response.json()
    assert all(item["lead_id"] == lead_id for item in data["items"])


def test_get_conversation_detail_returns_ordered_messages():
    listing = client.get("/api/conversations?page_size=1").json()
    conv_id = listing["items"][0]["id"]

    response = client.get(f"/api/conversations/{conv_id}")
    assert response.status_code == 200
    detail = response.json()

    assert detail["id"] == conv_id
    assert detail["lead_name"]
    timestamps = [m["sent_at"] for m in detail["messages"]]
    assert timestamps == sorted(timestamps)


def test_get_conversation_not_found():
    response = client.get("/api/conversations/999999999")
    assert response.status_code == 404
