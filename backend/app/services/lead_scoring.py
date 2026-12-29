"""
تقييم عملاء (Lead Scoring) حتمي وقابل للتفسير — بدون أي استدعاء للذكاء الاصطناعي.

مهم جدًا (من المواصفة الأصلية): السكور مش رقم عشوائي من الـ LLM. أي درجة/حرارة
هنا نتيجة قواعد واضحة يمكن شرحها لعميل مبيعات. الذكاء الاصطناعي لاحقًا (AI Copilot)
هيشرح السبب بس، مش هيغيّر الرقم.

يُستخدم هذا الملف من نظام الـ seed (لإعطاء بيانات ديمو متّسقة) ومن أي API/AI Copilot
مستقبلي لإعادة حساب السكور على بيانات حقيقية بنفس المنطق بالظبط.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.models.enums import LeadStatus, LeadTemperature

# نقاط أساسية لكل مرحلة في الـ pipeline — كلما تقدّم العميل زادت احتمالية الشراء
_STATUS_POINTS: dict[LeadStatus, int] = {
    LeadStatus.NEW: 15,
    LeadStatus.CONTACTED: 32,
    LeadStatus.QUALIFIED: 50,
    LeadStatus.VIEWING: 65,
    LeadStatus.NEGOTIATION: 80,
    LeadStatus.RESERVATION: 92,
    LeadStatus.CLOSED_WON: 100,
    LeadStatus.CLOSED_LOST: 15,
}


@dataclass(frozen=True)
class LeadScoreResult:
    score: int  # 0-100
    temperature: LeadTemperature
    reasons: list[str]
    recommended_next_action: str


def score_lead(
    *,
    status: LeadStatus,
    purchase_timeline_days: int,
    now: datetime,
    last_contact_at: datetime | None,
    next_follow_up_at: datetime | None,
) -> LeadScoreResult:
    reasons: list[str] = []

    status_points = _STATUS_POINTS[status]
    reasons.append(f"مرحلة الـ pipeline الحالية ({status.value}) = {status_points} نقطة")
    score = status_points

    # عملاء بيحتاجوا يقرروا بسرعة (< 3 أسابيع) أهم لأولوية المتابعة
    if purchase_timeline_days <= 21:
        score += 15
        reasons.append("مدة اتخاذ القرار قصيرة جدًا (≤ 21 يوم) (+15)")
    elif purchase_timeline_days <= 60:
        score += 8
        reasons.append("مدة اتخاذ القرار متوسطة (≤ 60 يوم) (+8)")

    # تواصل حديث = تفاعل إيجابي
    if last_contact_at is not None:
        days_since_contact = (now - last_contact_at).days
        if days_since_contact <= 3:
            score += 10
            reasons.append("تم التواصل خلال آخر 3 أيام (+10)")
        elif days_since_contact <= 14:
            score += 4
            reasons.append("تم التواصل خلال آخر 14 يوم (+4)")

    # متابعة متأخرة (overdue) = إشارة سلبية، العميل ممكن يبرد
    if (
        next_follow_up_at is not None
        and next_follow_up_at < now
        and status not in (LeadStatus.CLOSED_WON, LeadStatus.CLOSED_LOST)
    ):
        score -= 12
        reasons.append("متابعة متأخرة عن موعدها (overdue) (-12)")

    if status == LeadStatus.CLOSED_LOST:
        score = min(score, 20)
        reasons.append("العميل مغلق كـ closed_lost — لا يُعتبر فرصة نشطة")

    score = max(0, min(100, score))

    if score >= 70:
        temperature = LeadTemperature.HOT
    elif score >= 40:
        temperature = LeadTemperature.WARM
    else:
        temperature = LeadTemperature.COLD

    recommended_next_action = _recommend_action(status, temperature, next_follow_up_at, now)

    return LeadScoreResult(
        score=score,
        temperature=temperature,
        reasons=reasons,
        recommended_next_action=recommended_next_action,
    )


def _recommend_action(
    status: LeadStatus,
    temperature: LeadTemperature,
    next_follow_up_at: datetime | None,
    now: datetime,
) -> str:
    if status in (LeadStatus.CLOSED_WON, LeadStatus.CLOSED_LOST):
        return "لا يوجد إجراء مطلوب — الصفقة مغلقة"
    if next_follow_up_at is not None and next_follow_up_at < now:
        return "اتصل بالعميل فورًا — المتابعة متأخرة"
    if status == LeadStatus.NEW:
        return "أول اتصال/رسالة ترحيبية خلال 24 ساعة"
    if status == LeadStatus.QUALIFIED and temperature == LeadTemperature.HOT:
        return "رتّب معاينة عقار في أقرب وقت"
    if status == LeadStatus.NEGOTIATION:
        return "تابع شروط التفاوض ولا تترك العميل أكثر من يومين بدون رد"
    return "متابعة دورية حسب الجدول المحدد"
