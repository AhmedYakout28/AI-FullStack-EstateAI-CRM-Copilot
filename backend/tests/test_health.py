from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["demo_mode"] is True
    assert body["scope"] == "Alexandria resale residential only"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_demo_status():
    response = client.get("/api/demo/status")
    assert response.status_code == 200
    body = response.json()
    assert "ai_model" in body
    assert body["ai_model"] == "openrouter/free"
