"""
Intent Detection حتمي (قواعد + regex)، مش استدعاء LLM. الهدف: تحويل سؤال المستخدم
(عربي أو إنجليزي) لاسم أداة من TOOL_REGISTRY + باراميترات، زي المطلوب بالظبط في
معمارية المواصفة:

User → AI Copilot → Intent Detection → Tool Selection → CRM Tool → PostgreSQL →
Structured Result → LLM Explanation → User

لو محدّش قدر يحدد نية واضحة، بنرجّع None عشان الـ Copilot يقول صراحة إنه مش فاهم
بدل ما يخترع إجابة.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


def _contains_any(text: str, patterns: list[str]) -> bool:
    return any(p in text for p in patterns)


def _contains_all(text: str, words: list[str]) -> bool:
    """للعبارات العربية المكوّنة من كلمتين، بيدوّر على كل كلمة على حدة (مش الجملة
    بالحرف) عشان أدوات التعريف/الجمع العربي ('ال...'، الجمع، الضمائر) متكسّرش المطابقة."""
    return all(w in text for w in words)


_HOT_LEADS_PATTERNS = ["ساخن", "hot lead"]
_OVERDUE_PATTERNS = ["متابع", "overdue", "فات ميعاد", "follow-up", "followup"]
_PIPELINE_PATTERNS = ["pipeline", "مراحل المبيعات"]
_PIPELINE_WORD_GROUPS = [["خط", "مبيعات"]]
_AGENT_PERF_PATTERNS = ["agent performance", "conversion rate", "معدل تحويل"]
_AGENT_PERF_WORD_GROUPS = [["أداء", "وكل"]]
_MATCH_PATTERNS = ["يطابق", "match", "مناسب لعميل", "recommend"]
_MATCH_WORD_GROUPS = [["يناسب", "عميل"]]
_REQUIREMENTS_PATTERNS = ["requirements", "متطلبات", "تفضيلات"]
_PROPERTY_SEARCH_PATTERNS = ["عقار", "شقة", "شقق", "property", "properties", "فيلا"]
_KNOWLEDGE_PATTERNS = ["قاعدة المعرفة", "سياسة", "بروشور", "ملف", "مستند", "knowledge", "document", "policy", "brochure", "payment plan"]

_BEDROOMS_RE = re.compile(r"(\d+)\s*(?:غرف|غرفة|bed|bedroom)")
_PRICE_MILLION_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:مليون|million|m\b)", re.IGNORECASE)
_LEAD_ID_RE = re.compile(r"(?:lead|عميل)\D{0,5}(\d+)")
_AGENT_ID_RE = re.compile(r"(?:agent|وكيل)\D{0,5}(\d+)")


@dataclass(frozen=True)
class Intent:
    tool_name: str
    params: dict[str, Any] = field(default_factory=dict)
    matched_reason: str = ""


def _extract_location_name(query: str, known_locations: list[str]) -> str | None:
    """يدوّر على أي اسم حي من الأسماء الموجودة فعليًا في قاعدة البيانات داخل نص السؤال —
    مفيش أسماء أحياء هاردكودد هنا، بتوصل من الـ caller (مقروءة من جدول locations)."""
    for name in known_locations:
        if name and name.lower() in query.lower():
            return name
    return None


def detect_intent(
    query: str,
    *,
    known_location_names: list[str] | None = None,
    default_lead_id: int | None = None,
) -> Intent | None:
    q = query.strip()
    q_lower = q.lower()
    known_location_names = known_location_names or []

    lead_id_match = _LEAD_ID_RE.search(q_lower)
    explicit_lead_id = int(lead_id_match.group(1)) if lead_id_match else default_lead_id

    agent_id_match = _AGENT_ID_RE.search(q_lower)
    explicit_agent_id = int(agent_id_match.group(1)) if agent_id_match else None

    # 1) عملاء ساخنون / مين أتصل بيهم النهاردة
    if _contains_any(q_lower, _HOT_LEADS_PATTERNS):
        return Intent("get_hot_leads", {"limit": 10}, "طلب عملاء ساخنين")

    # 2) متابعات متأخرة
    if _contains_any(q_lower, _OVERDUE_PATTERNS):
        return Intent("get_overdue_followups", {"limit": 10}, "طلب متابعات متأخرة")

    # 3) خط المبيعات / الـ pipeline
    if _contains_any(q_lower, _PIPELINE_PATTERNS) or any(
        _contains_all(q_lower, group) for group in _PIPELINE_WORD_GROUPS
    ):
        return Intent("get_sales_pipeline", {}, "طلب حالة خط المبيعات")

    # 4) أداء الوكلاء
    if _contains_any(q_lower, _AGENT_PERF_PATTERNS) or any(
        _contains_all(q_lower, group) for group in _AGENT_PERF_WORD_GROUPS
    ):
        return Intent("get_agent_performance", {"agent_id": explicit_agent_id}, "طلب أداء الوكلاء")

    # 5) مطابقة عقارات لعميل معيّن
    matches_intent = _contains_any(q_lower, _MATCH_PATTERNS) or any(
        _contains_all(q_lower, group) for group in _MATCH_WORD_GROUPS
    )
    if matches_intent and explicit_lead_id is not None:
        return Intent(
            "match_properties_to_client",
            {"lead_id": explicit_lead_id, "limit": 5},
            "طلب مطابقة عقارات لعميل",
        )

    # 6) متطلبات/تفضيلات عميل معيّن
    if _contains_any(q_lower, _REQUIREMENTS_PATTERNS) and explicit_lead_id is not None:
        return Intent("get_client_requirements", {"lead_id": explicit_lead_id}, "طلب متطلبات عميل")

    # 7) سؤال عن عميل معيّن (تفاصيله / درجته / سبب كونه حار)
    if explicit_lead_id is not None:
        return Intent("get_lead", {"lead_id": explicit_lead_id}, "طلب تفاصيل عميل محدد")

    # 8) سؤال في قاعدة المعرفة / RAG
    if _contains_any(q_lower, _KNOWLEDGE_PATTERNS):
        return Intent("search_knowledge", {"query": q, "limit": 5}, "طلب بحث في قاعدة المعرفة")

    # 9) بحث عن عقارات (فلاتر: سعر بالمليون، عدد غرف، اسم حي معروف من الداتابيز)
    if _contains_any(q_lower, _PROPERTY_SEARCH_PATTERNS):
        params: dict[str, Any] = {"limit": 10}
        bedrooms_match = _BEDROOMS_RE.search(q_lower)
        if bedrooms_match:
            params["bedrooms"] = int(bedrooms_match.group(1))
        price_match = _PRICE_MILLION_RE.search(q_lower)
        if price_match:
            params["max_price"] = int(float(price_match.group(1)) * 1_000_000)
        if "بحر" in q_lower or "sea view" in q_lower:
            params["has_sea_view"] = True
        location = _extract_location_name(q, known_location_names)
        if location:
            params["location_name"] = location
        return Intent("search_properties", params, "طلب بحث عن عقارات")

    return None
