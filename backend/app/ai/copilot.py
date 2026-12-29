"""
AI Sales Copilot orchestrator — ينفّذ بالحرف تدفّق المواصفة:

User → AI Copilot → Intent Detection → Tool Selection → CRM Tool → PostgreSQL →
Structured Result → LLM Explanation → User

قاعدة صارمة: الخطوات الأربعة الأولى (حتى "Structured Result") حتمية بالكامل ولا تلمس
أي LLM. الـ LLM يُستدعى مرة واحدة بس، في الآخر، عشان "يشرح" النتيجة الجاهزة بجملة
عربية طبيعية — ومينفعش يضيف بيانات مش موجودة في الـ structured_result.

لو الذكاء الاصطناعي مش متاح (مفيش OPENROUTER_API_KEY، أو حصل rate limit/timeout)،
الـ CRM يفضل شغّال ويرجّع النتيجة الخام (structured) + رسالة واضحة إن الشرح النصي
مش متاح دلوقتي — بدل ما يوقّع الطلب بالكامل.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.intent import detect_intent
from app.ai.openrouter_provider import OpenRouterProvider
from app.ai.provider import AIProviderError, LLMMessage, LLMProvider
from app.ai.tools import TOOL_REGISTRY
from app.core.config import get_settings
from app.models.ai_interaction import AIInteraction
from app.models.location import Location

_SYSTEM_PROMPT = (
    "أنت مساعد مبيعات عقاري لشركة EstateAI في الإسكندرية (إعادة بيع فقط). "
    "بتتكلم عربي بسيط وواضح لوكيل مبيعات. "
    "مهم جدًا: اشرح فقط البيانات الموجودة في 'النتيجة' اللي هتوصلك — ممنوع تخترع أي "
    "عقار أو عميل أو رقم مش موجود فيها. لو النتيجة فاضية، قول إنه مفيش نتائج مطابقة "
    "بدل ما تقترح حاجة من عندك."
)


@dataclass(frozen=True)
class CopilotResult:
    tool_used: str | None
    structured_result: dict[str, Any]
    explanation: str
    ai_enabled: bool
    latency_ms: int


def _get_known_location_names(db: Session) -> list[str]:
    rows = db.execute(select(Location.name_ar, Location.name_en)).all()
    names: list[str] = []
    for ar, en in rows:
        names.extend([ar, en])
    return names


def _build_provider() -> LLMProvider | None:
    settings = get_settings()
    if not settings.ai_enabled:
        return None
    return OpenRouterProvider(settings)


def run_copilot_query(
    db: Session,
    query: str,
    *,
    organization_id: int,
    agent_id: int | None = None,
    lead_id: int | None = None,
) -> CopilotResult:
    started_at = time.monotonic()

    # 1) Intent Detection + 2) Tool Selection — حتمي بالكامل
    known_locations = _get_known_location_names(db)
    intent = detect_intent(query, known_location_names=known_locations, default_lead_id=lead_id)

    if intent is None:
        structured_result: dict[str, Any] = {
            "tool": None,
            "message": "مش قادر أحدد المطلوب بالظبط.",
        }
        explanation = (
            "معلش، مش قادر أفهم طلبك بدقة. جرّب تسأل عن: عملاء ساخنين، متابعات متأخرة، "
            "بحث عن عقارات (بسعر/عدد غرف/حي)، تفاصيل عميل معيّن، مطابقة عقارات لعميل، "
            "خط المبيعات، أو أداء الوكلاء."
        )
        latency_ms = int((time.monotonic() - started_at) * 1000)
        _log_interaction(
            db,
            organization_id=organization_id,
            agent_id=agent_id,
            lead_id=lead_id,
            query=query,
            tool_used=None,
            explanation=explanation,
            model_used="none",
            latency_ms=latency_ms,
            was_successful=False,
        )
        return CopilotResult(
            tool_used=None,
            structured_result=structured_result,
            explanation=explanation,
            ai_enabled=False,
            latency_ms=latency_ms,
        )

    # 3) Tool execution (CRM Tool → PostgreSQL) — حتمي بالكامل
    tool_fn = TOOL_REGISTRY[intent.tool_name]
    structured_result = tool_fn(db, organization_id=organization_id, **intent.params)

    # 4) LLM Explanation — الخطوة الوحيدة اللي بتستخدم ذكاء اصطناعي، وبس للشرح
    provider = _build_provider()
    settings = get_settings()

    if provider is None:
        explanation = (
            "الذكاء الاصطناعي مش مفعّل حاليًا (مفيش OPENROUTER_API_KEY) — دي النتائج الخام "
            "من قاعدة البيانات مباشرة، بدون شرح نصي بالعربي."
        )
        model_used = "none"
        was_successful = True
    else:
        try:
            response = provider.complete(
                [
                    LLMMessage(role="system", content=_SYSTEM_PROMPT),
                    LLMMessage(
                        role="user",
                        content=(
                            f"سؤال المستخدم: {query}\n\n"
                            f"النتيجة الفعلية من قاعدة البيانات (JSON):\n{json.dumps(structured_result, ensure_ascii=False, default=str)}\n\n"
                            "اشرح النتيجة دي في 2-4 جمل عربية بسيطة لوكيل مبيعات."
                        ),
                    ),
                ],
                max_tokens=400,
            )
            explanation = response.content
            model_used = response.model
            was_successful = True
        except AIProviderError as exc:
            explanation = (
                "تعذّر الحصول على شرح نصي من الذكاء الاصطناعي حاليًا "
                f"({exc.__class__.__name__}) — دي النتائج الخام من قاعدة البيانات."
            )
            model_used = settings.OPENROUTER_MODEL
            was_successful = False

    latency_ms = int((time.monotonic() - started_at) * 1000)
    _log_interaction(
        db,
        organization_id=organization_id,
        agent_id=agent_id,
        lead_id=lead_id,
        query=query,
        tool_used=intent.tool_name,
        explanation=explanation,
        model_used=model_used,
        latency_ms=latency_ms,
        was_successful=was_successful,
    )

    return CopilotResult(
        tool_used=intent.tool_name,
        structured_result=structured_result,
        explanation=explanation,
        ai_enabled=provider is not None,
        latency_ms=latency_ms,
    )


def _log_interaction(
    db: Session,
    *,
    organization_id: int,
    agent_id: int | None,
    lead_id: int | None,
    query: str,
    tool_used: str | None,
    explanation: str,
    model_used: str,
    latency_ms: int,
    was_successful: bool,
) -> None:
    """سجل تدقيق لكل استعلام Copilot — للشفافية ولاحقًا لتحليل أداء الذكاء الاصطناعي."""
    interaction = AIInteraction(
        organization_id=organization_id,
        agent_id=agent_id,
        lead_id=lead_id,
        user_query=query,
        tool_used=tool_used,
        model_used=model_used,
        response_summary=explanation[:2000],
        latency_ms=latency_ms,
        was_successful=was_successful,
    )
    db.add(interaction)
    db.commit()
