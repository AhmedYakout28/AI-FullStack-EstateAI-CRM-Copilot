"""
هذا هو المكان الوحيد في المشروع كله اللي فيه أسماء أحياء الإسكندرية مكتوبة صراحةً.
الغرض منه هو تعبئة جدول `locations` وقت الـ seed فقط. أي كود تاني (API، matching،
الذكاء الاصطناعي...) يجب أن يستعلم عن الأحياء من قاعدة البيانات، مش يكرر الأسماء هنا.

كل حي معه نطاق سعر تقريبي للمتر (EGP/sqm) لضمان أسعار واقعية ومتّسقة داخليًا فقط
(مش بيانات سوق حقيقية) — حسب اشتراط "شقة 250م في سان ستيفانو أسعارها مختلفة عن حي تاني".
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class NeighborhoodSeed:
    name_ar: str
    name_en: str
    is_coastal: bool
    price_per_sqm_min: int
    price_per_sqm_max: int


@dataclass(frozen=True)
class ZoneSeed:
    name_ar: str
    name_en: str
    neighborhoods: tuple[NeighborhoodSeed, ...]


ALEXANDRIA_ZONES: tuple[ZoneSeed, ...] = (
    ZoneSeed(
        name_ar="وسط وشرق الإسكندرية الراقي",
        name_en="Central & Upscale East Alexandria",
        neighborhoods=(
            NeighborhoodSeed("سموحة", "Smouha", False, 28_000, 45_000),
            NeighborhoodSeed("كفر عبده", "Kafr Abdo", False, 40_000, 70_000),
            NeighborhoodSeed("لوران", "Louran", False, 30_000, 48_000),
            NeighborhoodSeed("سيدي جابر", "Sidi Gaber", True, 32_000, 55_000),
            NeighborhoodSeed("الرشدي", "Roushdy", True, 42_000, 75_000),
            NeighborhoodSeed("جليم", "Gleem", True, 45_000, 85_000),
            NeighborhoodSeed("سان ستيفانو", "San Stefano", True, 60_000, 120_000),
            NeighborhoodSeed("سبورتنج", "Sporting", False, 26_000, 42_000),
        ),
    ),
    ZoneSeed(
        name_ar="شرق الإسكندرية",
        name_en="Eastern Alexandria",
        neighborhoods=(
            NeighborhoodSeed("ميامي", "Miami", True, 22_000, 38_000),
            NeighborhoodSeed("سيدي بشر", "Sidi Bishr", True, 18_000, 32_000),
            NeighborhoodSeed("المندرة", "Mandara", True, 15_000, 26_000),
            NeighborhoodSeed("العصافرة", "Asafra", True, 17_000, 29_000),
        ),
    ),
    ZoneSeed(
        name_ar="غرب الإسكندرية",
        name_en="Western Alexandria",
        neighborhoods=(
            NeighborhoodSeed("العجمي", "Agami", True, 14_000, 24_000),
            NeighborhoodSeed("برج العرب", "Borg El Arab", False, 9_000, 16_000),
        ),
    ),
)
