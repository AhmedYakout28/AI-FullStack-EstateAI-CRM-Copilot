"""
اختبارات AI Copilot. البيئة هنا مفيش فيها OPENROUTER_API_KEY، فده بالظبط بيثبت إن
الـ CRM بيرجّع نتائج حقيقية وصحيحة حتى من غير ذكاء اصطناعي فعلي (fallback آمن).
"""

from __future__ import annotations

from app.ai.intent import detect_intent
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


# --------------------------------------------------------------------------
# Intent detection (وحدات - بدون DB)
# --------------------------------------------------------------------------


def test_detect_hot_leads_intent_despite_arabic_prefixes():
    intent = detect_intent("مين العملاء الساخنين اللي المفروض أتصل بيهم؟")
    assert intent is not None
    assert intent.tool_name == "get_hot_leads"


def test_detect_overdue_intent():
    intent = detect_intent("في متابعات متأخرة النهاردة؟")
    assert intent is not None
    assert intent.tool_name == "get_overdue_followups"


def test_detect_property_search_intent_with_filters():
    intent = detect_intent(
        "عايز شقة في سموحة تحت 5 مليون 3 غرف",
        known_location_names=["سموحة", "Smouha"],
    )
    assert intent is not None
    assert intent.tool_name == "search_properties"
    assert intent.params["bedrooms"] == 3
    assert intent.params["max_price"] == 5_000_000
    assert intent.params["location_name"] == "سموحة"


def test_detect_pipeline_intent():
    intent = detect_intent("عايز أعرف خط المبيعات دلوقتي")
    assert intent is not None
    assert intent.tool_name == "get_sales_pipeline"


def test_detect_agent_performance_intent():
    intent = detect_intent("عايز أشوف أداء الوكلاء")
    assert intent is not None
    assert intent.tool_name == "get_agent_performance"


def test_detect_lead_details_intent_by_id():
    intent = detect_intent("ليه العميل رقم 640 مصنف كده؟")
    assert intent is not None
    assert intent.tool_name == "get_lead"
    assert intent.params["lead_id"] == 640


def test_unrelated_question_returns_no_intent():
    assert detect_intent("ما هي عاصمة فرنسا؟") is None


# --------------------------------------------------------------------------
# Endpoint فعلي (يحتاج DB مزروعة بـ python -m app.seed)
# --------------------------------------------------------------------------


def test_copilot_hot_leads_query_returns_real_data():
    res = client.post("/api/copilot/query", json={"query": "مين العملاء الساخنين؟"})
    assert res.status_code == 200
    body = res.json()
    assert body["tool_used"] == "get_hot_leads"
    assert body["structured_result"]["count"] >= 0
    assert body["ai_enabled"] is False  # مفيش OPENROUTER_API_KEY في بيئة الاختبار
    assert "خام" in body["explanation"] or "غير متاح" in body["explanation"]


def test_copilot_unrelated_question_does_not_call_any_tool():
    res = client.post("/api/copilot/query", json={"query": "ما هي عاصمة فرنسا؟"})
    assert res.status_code == 200
    body = res.json()
    assert body["tool_used"] is None


def test_copilot_property_search_never_invents_properties():
    """كل عقار في الرد لازم يكون موجود فعليًا في قاعدة البيانات (نفس السعر/الغرف)."""
    res = client.post("/api/copilot/query", json={"query": "عايز شقة تحت 3 مليون في العجمي"})
    assert res.status_code == 200
    body = res.json()
    assert body["tool_used"] == "search_properties"
    for prop in body["structured_result"]["properties"]:
        assert prop["price_egp"] <= 3_000_000

        verify = client.get(f"/api/properties/{prop['id']}")
        assert verify.status_code == 200
        assert verify.json()["price_egp"] == prop["price_egp"]


def test_copilot_lead_details_includes_deterministic_score_explanation():
    lead_res = client.get("/api/leads", params={"page_size": 1})
    lead_id = lead_res.json()["items"][0]["id"]

    res = client.post("/api/copilot/query", json={"query": f"تفاصيل العميل رقم {lead_id}"})
    assert res.status_code == 200
    body = res.json()
    assert body["tool_used"] == "get_lead"
    assert body["structured_result"]["found"] is True
    assert "reasons" in body["structured_result"]["score_explanation"]
    assert len(body["structured_result"]["score_explanation"]["reasons"]) > 0


def test_copilot_logs_ai_interaction(monkeypatch=None):
    res = client.post("/api/copilot/query", json={"query": "خط المبيعات"})
    assert res.status_code == 200

    from app.db.database import SessionLocal
    from app.models.ai_interaction import AIInteraction

    db = SessionLocal()
    try:
        last = db.query(AIInteraction).order_by(AIInteraction.id.desc()).first()
        assert last is not None
        assert last.tool_used == "get_sales_pipeline"
    finally:
        db.close()
