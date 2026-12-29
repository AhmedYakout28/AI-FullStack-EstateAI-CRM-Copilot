"""
10 شخصيات عملاء (Personas) كما في مواصفة الديمو. كل شخصية بترجّح صفات معيّنة
(ميزانية، مدة قرار، تفضيلات) تُستخدم في توليد Leads واقعية ومتّسقة داخليًا.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Persona:
    key: str
    label_ar: str
    budget_min: int
    budget_max: int
    purpose: str  # "living" | "investment"
    timeline_days_range: tuple[int, int]
    requires_elevator: bool = False
    requires_furnished: bool = False
    requires_sea_view: bool = False
    prefers_coastal: bool = False
    urgent: bool = False


PERSONAS: tuple[Persona, ...] = (
    Persona("first_time_buyer", "مشترٍ لأول مرة", 1_800_000, 3_500_000, "living", (60, 180)),
    Persona("investor", "مستثمر", 2_500_000, 8_000_000, "investment", (30, 120)),
    Persona("family_upgrading", "عائلة بتكبّر شقتها", 3_500_000, 7_000_000, "living", (45, 150)),
    Persona(
        "relocating_to_alex",
        "مقبل على الإسكندرية من محافظة تانية",
        2_500_000,
        6_000_000,
        "living",
        (30, 90),
    ),
    Persona(
        "luxury_buyer",
        "مشترٍ فئة فاخرة",
        7_000_000,
        20_000_000,
        "living",
        (30, 180),
        requires_sea_view=True,
        prefers_coastal=True,
    ),
    Persona("budget_conscious", "مشترٍ بميزانية محدودة", 1_200_000, 2_200_000, "living", (60, 200)),
    Persona(
        "sea_view_seeker",
        "مهتم بإطلالة بحر",
        3_000_000,
        9_000_000,
        "living",
        (30, 150),
        requires_sea_view=True,
        prefers_coastal=True,
    ),
    Persona(
        "needs_elevator",
        "محتاج أسانسير (كبار سن/أطفال)",
        2_000_000,
        5_000_000,
        "living",
        (30, 150),
        requires_elevator=True,
    ),
    Persona(
        "needs_furnished",
        "محتاج شقة مفروشة",
        2_200_000,
        6_000_000,
        "living",
        (15, 60),
        requires_furnished=True,
    ),
    Persona(
        "urgent_timeline",
        "قرار عاجل",
        2_000_000,
        6_500_000,
        "living",
        (7, 21),
        urgent=True,
    ),
)
