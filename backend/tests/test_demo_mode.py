"""
اختبارات Demo Mode API + الـ 8 سيناريوهات. تعمل دورة كاملة فعلية على قاعدة بيانات
حقيقية: reset -> تأكيد إنها فاضية -> generate -> رفض generate تاني -> regenerate.
آخر خطوة بترجّع البيانات لحالتها الطبيعية (regenerate) عشان باقي الاختبارات في
الـ suite تلاقي بيانات موجودة.
"""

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


def test_demo_status_reports_counts_and_ai_state():
    res = client.get("/api/demo/status")
    assert res.status_code == 200
    body = res.json()
    assert body["is_demo_environment"] is True
    assert body["ai_model"] == "openrouter/free"
    assert "leads" in body["counts"]


def test_reset_generate_regenerate_full_cycle():
    # 1) reset -> لازم يبقى فاضي تمامًا
    reset_res = client.post("/api/demo/reset")
    assert reset_res.status_code == 200
    assert all(v == 0 for v in reset_res.json()["counts"].values())

    status_res = client.get("/api/demo/status")
    assert status_res.json()["is_empty"] is True

    # 2) generate -> ينجح لأن القاعدة فاضية
    generate_res = client.post("/api/demo/generate")
    assert generate_res.status_code == 200
    generated = generate_res.json()
    assert generated["success"] is True
    assert generated["counts"]["leads"] == 200
    assert generated["counts"]["properties"] == 500

    # 3) generate تاني على بيانات موجودة -> لازم يترفض بـ 409
    second_generate = client.post("/api/demo/generate")
    assert second_generate.status_code == 409

    # 4) regenerate -> ينجح ويرجع نفس الأرقام بالظبط (حتمية الـ seed)
    regenerate_res = client.post("/api/demo/regenerate")
    assert regenerate_res.status_code == 200
    regenerated = regenerate_res.json()
    assert regenerated["success"] is True
    assert regenerated["counts"] == generated["counts"]


def test_list_scenarios_returns_all_eight():
    res = client.get("/api/demo/scenarios")
    assert res.status_code == 200
    scenarios = res.json()
    assert len(scenarios) == 8
    keys = {s["key"] for s in scenarios}
    assert "hot_leads_today" in keys
    assert "top_agents_by_conversion" in keys


def test_scenario_hot_leads_today():
    res = client.post("/api/demo/scenarios/hot_leads_today")
    assert res.status_code == 200
    body = res.json()
    assert body["result"]["tool"] == "get_hot_leads"


def test_scenario_smouha_3br_under_5m_returns_only_matching_properties():
    res = client.post("/api/demo/scenarios/smouha_3br_under_5m")
    assert res.status_code == 200
    for prop in res.json()["result"]["properties"]:
        assert prop["bedrooms"] == 3
        assert prop["price_egp"] <= 5_000_000
        assert prop["location"] == "سموحة"


def test_scenario_viewed_not_negotiated_excludes_negotiation_and_beyond():
    res = client.post("/api/demo/scenarios/viewed_not_negotiated")
    assert res.status_code == 200
    excluded = {"negotiation", "reservation", "closed_won", "closed_lost"}
    for lead in res.json()["result"]["leads"]:
        assert lead["status"] not in excluded


def test_scenario_best_matches_for_client_with_explicit_lead():
    lead_res = client.get("/api/leads", params={"page_size": 1})
    lead_id = lead_res.json()["items"][0]["id"]

    res = client.post(f"/api/demo/scenarios/best_matches_for_client?lead_id={lead_id}")
    assert res.status_code == 200
    assert res.json()["result"]["found"] is True


def test_scenario_top_agents_sorted_by_conversion_rate_descending():
    res = client.post("/api/demo/scenarios/top_agents_by_conversion")
    assert res.status_code == 200
    rates = [a["conversion_rate_percent"] for a in res.json()["result"]["agents"]]
    assert rates == sorted(rates, reverse=True)


def test_unknown_scenario_returns_404():
    res = client.post("/api/demo/scenarios/does_not_exist")
    assert res.status_code == 404
