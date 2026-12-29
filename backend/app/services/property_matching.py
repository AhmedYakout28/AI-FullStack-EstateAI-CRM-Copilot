"""
مطابقة عقارات↔عميل حتمية بالكامل (فلترة + سكور)، بدون أي استدعاء LLM.

يُستخدم من نظام الـ seed (لبناء معاينات/صفقات واقعية) ولاحقًا من AI Property
Recommendation و AI Sales Copilot: الذكاء الاصطناعي ياخد نتيجة هذه الدالة فقط
ويشرحها، ولا يخترع عقارات مش موجودة فعليًا في القاعدة.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import PropertyAvailability
from app.models.lead import Lead
from app.models.property import Property


@dataclass(frozen=True)
class PropertyMatch:
    property: Property
    score: int  # 0-100
    reasons: list[str]


def match_properties(
    lead: Lead,
    properties: list[Property],
    *,
    limit: int = 10,
    require_available: bool = True,
) -> list[PropertyMatch]:
    matches: list[PropertyMatch] = []

    for prop in properties:
        if require_available and prop.availability != PropertyAvailability.AVAILABLE.value:
            continue

        # قيود صارمة (hard filters): متطلبات صريحة من العميل لازم تتحقق
        if lead.requires_sea_view and not prop.has_sea_view:
            continue
        if lead.requires_elevator and not prop.has_elevator:
            continue
        if lead.requires_furnished and not prop.is_furnished:
            continue

        score = 0
        reasons: list[str] = []

        if lead.budget_min_egp <= prop.price_egp <= lead.budget_max_egp:
            score += 40
            reasons.append("السعر داخل ميزانية العميل")
        else:
            over = min(
                abs(prop.price_egp - lead.budget_min_egp),
                abs(prop.price_egp - lead.budget_max_egp),
            )
            ratio = over / max(lead.budget_max_egp, 1)
            if ratio <= 0.15:
                score += 20
                reasons.append("السعر قريب من الميزانية (خارجها بحد أقصى 15%)")

        if prop.location_id in (lead.preferred_location_ids or []):
            score += 25
            reasons.append("الموقع ضمن الأحياء المفضّلة للعميل")

        if lead.preferred_property_type and prop.property_type == lead.preferred_property_type:
            score += 15
            reasons.append("نوع العقار يطابق تفضيل العميل")

        if lead.preferred_bedrooms is not None:
            diff = abs(prop.bedrooms - lead.preferred_bedrooms)
            if diff == 0:
                score += 10
                reasons.append("عدد الغرف مطابق تمامًا")
            elif diff == 1:
                score += 5
                reasons.append("عدد الغرف قريب من المطلوب (فرق غرفة واحدة)")

        if lead.requires_sea_view and prop.has_sea_view:
            score += 5
        if lead.requires_elevator and prop.has_elevator:
            score += 3
        if lead.requires_furnished and prop.is_furnished:
            score += 2

        if score > 0:
            matches.append(PropertyMatch(property=prop, score=min(100, score), reasons=reasons))

    matches.sort(key=lambda m: m.score, reverse=True)
    return matches[:limit]
