"""
توليد محادثات (Conversations) ورسائل تجريبية، وسجل تدقيق (ai_interactions) لاستخدام
سابق وهمي للـ AI Copilot — كل ده بيانات ديمو، مفيش أي استدعاء فعلي لـ OpenRouter هنا.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.agent import Agent
from app.models.ai_interaction import AIInteraction
from app.models.conversation import Conversation, ConversationMessage
from app.models.enums import LeadStatus, MessageSender
from app.models.lead import Lead

_CLIENT_LINES = [
    "السلام عليكم، لسه العرض ده متاح؟",
    "الميزانية عندي محدودة شوية، فيه خيارات أرخص؟",
    "ممكن أعرف الموقع بالظبط والدور كام؟",
    "حابب أعاين الشقة الأسبوع الجاي لو ممكن.",
    "السعر ده فيه مجال تفاوض ولا نهائي؟",
    "شكرًا، هرجعلك بعد ما أتكلم مع أهلي.",
    "فيه تشطيب سوبر لوكس ولا محتاجة تجديد؟",
    "قريبة من البحر ولا لأ؟",
]

_AGENT_LINES = [
    "أهلًا بيك، أيوه العرض متاح لحد دلوقتي.",
    "تحت أمرك، هبعتلك تفاصيل أكتر عن العقار.",
    "ممكن نحدد ميعاد معاينة في أي وقت يناسبك.",
    "السعر قابل للتفاوض بنسبة بسيطة حسب طريقة الدفع.",
    "هل حضرتك مهتم بمنطقة معينة تحديدًا؟",
    "هبعتلك كمان شوية خيارات قريبة من ميزانيتك.",
    "تمام، في انتظار ردك.",
]

_AI_COPILOT_LINES = [
    "ملخص: العميل مهتم بالسعر والموقع، ميزانيته متوافقة مع العرض الحالي تقريبًا.",
    "تنبيه: العميل أبدى اعتراض على السعر أكثر من مرة — قد يحتاج عرض بديل أرخص.",
]

_COPILOT_QUERIES = [
    "أي العملاء الساخنة اللي لسه ما اتكلمناش معاهم من 3 أيام؟",
    "دور على شقق تحت 5 مليون في سموحة 3 غرف.",
    "اكتب رسالة متابعة واتساب للعميل ده.",
    "لخّصلي آخر محادثة مع العميل ده.",
    "ليه العميل ده متصنّف hot؟",
    "أنهي العقارات بتتطابق مع متطلبات العميل ده؟",
    "إيه حالة الـ pipeline دلوقتي؟",
    "مين أفضل وكيل من حيث معدل الإغلاق؟",
]

_COPILOT_TOOLS = [
    "get_hot_leads",
    "search_properties",
    "get_overdue_followups",
    "match_properties_to_client",
    "get_lead",
    "get_sales_pipeline",
    "get_agent_performance",
]


def generate_conversations(
    db: Session, rng: random.Random, leads: list[Lead], agents: list[Agent], now: datetime
) -> tuple[list[Conversation], int]:
    conversations: list[Conversation] = []
    message_count = 0

    for lead in leads:
        status = LeadStatus(lead.status)
        if status == LeadStatus.NEW:
            continue  # لسه محدش كلّمه

        conv = Conversation(
            lead_id=lead.id,
            agent_id=lead.assigned_agent_id,
            channel=rng.choice(["whatsapp", "phone", "email"]),
            is_demo=True,
            created_at=lead.created_at,
        )
        db.add(conv)
        db.flush()
        conversations.append(conv)

        n_messages = rng.randint(3, 7)
        window_end = min(lead.last_contact_at or now, now)
        span = max((window_end - lead.created_at).total_seconds(), 3600)

        senders = []
        for i in range(n_messages):
            senders.append(MessageSender.CLIENT if i % 2 == 0 else MessageSender.AGENT)
        if rng.random() < 0.25:
            senders.append(MessageSender.AI_COPILOT)

        for i, sender in enumerate(senders):
            sent_at = lead.created_at + timedelta(seconds=span * (i + 1) / (len(senders) + 1))
            if sender == MessageSender.CLIENT:
                content = rng.choice(_CLIENT_LINES)
            elif sender == MessageSender.AGENT:
                content = rng.choice(_AGENT_LINES)
            else:
                content = rng.choice(_AI_COPILOT_LINES)
            db.add(
                ConversationMessage(
                    conversation_id=conv.id,
                    sender=sender.value,
                    content=content,
                    sent_at=min(sent_at, now),
                )
            )
            message_count += 1

    db.flush()
    return conversations, message_count


def generate_ai_interactions(
    db: Session,
    rng: random.Random,
    leads: list[Lead],
    agents: list[Agent],
    count: int,
    now: datetime,
) -> list[AIInteraction]:
    """سجل تدقيق وهمي لاستخدام سابق للـ AI Copilot — يوضح للفريق شكل الـ audit log
    قبل ما يتوصل فعليًا بـ OpenRouter. model_used بياخد نفس قيمة الإعداد الحالي
    (OPENROUTER_MODEL) عشان يفضل متسق مع باقي التطبيق."""
    settings = get_settings()
    interactions: list[AIInteraction] = []
    contactable_leads = [ld for ld in leads if ld.status != LeadStatus.NEW.value] or leads

    for _ in range(count):
        lead = rng.choice(contactable_leads)
        agent_id = lead.assigned_agent_id or rng.choice(agents).id
        tool = rng.choice(_COPILOT_TOOLS)
        was_successful = rng.random() > 0.06  # نسبة صغيرة تحاكي rate limit/timeout حقيقي
        interactions.append(
            AIInteraction(
                agent_id=agent_id,
                lead_id=lead.id,
                user_query=rng.choice(_COPILOT_QUERIES),
                tool_used=tool,
                model_used=settings.OPENROUTER_MODEL,
                response_summary=(
                    "تم الرد بنجاح بناءً على بيانات CRM الفعلية."
                    if was_successful
                    else "فشل الاستدعاء (rate limit/timeout) — تم عرض رسالة بديلة للمستخدم."
                ),
                latency_ms=rng.randint(400, 4500),
                was_successful=was_successful,
                created_at=now - timedelta(days=rng.randint(0, 60), hours=rng.randint(0, 23)),
            )
        )

    db.add_all(interactions)
    db.flush()
    return interactions
