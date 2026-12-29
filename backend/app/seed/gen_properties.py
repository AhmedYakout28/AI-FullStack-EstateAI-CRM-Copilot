"""
توليد عقارات إعادة بيع (resale) صناعية بالكامل للإسكندرية.

السعر مبني دائمًا على `price_per_sqm` الخاص بالحي (من locations_data.py) مضروبًا في
المساحة، مع معاملات تعديل بسيطة (تشطيب / عمر المبنى / إطلالة بحر) — عشان يبقى
"شقة 250م في سان ستيفانو" فعلاً أغلى من نفس المساحة في حي تاني، لكن يفضل الرقم
نفسه بيانات ديمو داخلية مش سعر سوق حقيقي.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.enums import (
    FinishingStatus,
    PropertyAvailability,
    PropertyType,
    SellerType,
)
from app.models.property import Property
from app.seed.data_sources import RawPropertyRecord
from app.seed.gen_locations import SeededNeighborhood
from app.seed.ids import demo_public_id

# (property_type, weight, (min_bedrooms, max_bedrooms), (min_area, max_area))
_TYPE_PROFILE: list[tuple[PropertyType, float, tuple[int, int], tuple[int, int]]] = [
    (PropertyType.APARTMENT, 0.58, (1, 4), (60, 220)),
    (PropertyType.STUDIO, 0.10, (0, 1), (35, 55)),
    (PropertyType.DUPLEX, 0.10, (3, 5), (180, 320)),
    (PropertyType.PENTHOUSE, 0.06, (3, 5), (200, 380)),
    (PropertyType.VILLA, 0.08, (4, 6), (280, 550)),
    (PropertyType.TOWNHOUSE, 0.08, (3, 5), (220, 400)),
]

_FINISHING_PROFILE: list[tuple[FinishingStatus, float, float]] = [
    # (status, weight, price multiplier)
    (FinishingStatus.SUPER_LUX, 0.20, 1.15),
    (FinishingStatus.LUX, 0.45, 1.00),
    (FinishingStatus.SEMI_FINISHED, 0.20, 0.85),
    (FinishingStatus.CORE_AND_SHELL, 0.10, 0.70),
    (FinishingStatus.NEEDS_RENOVATION, 0.05, 0.60),
]

_AVAILABILITY_PROFILE: list[tuple[PropertyAvailability, float]] = [
    (PropertyAvailability.AVAILABLE, 0.70),
    (PropertyAvailability.UNDER_NEGOTIATION, 0.12),
    (PropertyAvailability.RESERVED, 0.08),
    (PropertyAvailability.SOLD, 0.10),
]

_SELLER_PROFILE: list[tuple[SellerType, float]] = [
    (SellerType.OWNER, 0.60),
    (SellerType.AGENT, 0.25),
    (SellerType.DEVELOPER_RESALE, 0.15),
]


def _weighted_choice(rng: random.Random, options: list[tuple]) -> tuple:
    weights = [o[1] for o in options]
    return rng.choices(options, weights=weights, k=1)[0]


def _round_price(value: float) -> int:
    return max(300_000, int(round(value / 5_000)) * 5_000)


def generate_synthetic_property_records(
    rng: random.Random,
    neighborhoods: list[SeededNeighborhood],
    count: int,
) -> list[RawPropertyRecord]:
    """يرجّع سجلات خام (RawPropertyRecord) — مش موديلات DB — عشان يفضل ممكن
    نمرّرها عبر أي PropertyDataSource تاني (CSV/JSON) بنفس الشكل."""
    records: list[RawPropertyRecord] = []

    for _ in range(count):
        nb = rng.choice(neighborhoods)
        ptype, _, (min_bed, max_bed), (min_area, max_area) = _weighted_choice(rng, _TYPE_PROFILE)
        finishing, _, price_mult = _weighted_choice(rng, _FINISHING_PROFILE)
        availability, _ = _weighted_choice(rng, _AVAILABILITY_PROFILE)
        seller_type, _ = _weighted_choice(rng, _SELLER_PROFILE)

        bedrooms = rng.randint(min_bed, max_bed)
        area = rng.randint(min_area, max_area)
        bathrooms = max(1, min(bedrooms, rng.randint(max(1, bedrooms - 1), bedrooms + 1)))

        is_house_type = ptype in (PropertyType.VILLA, PropertyType.TOWNHOUSE)
        if is_house_type:
            floor, total_floors = 0, rng.randint(2, 3)
            has_elevator = False
            has_parking = True
        else:
            total_floors = rng.randint(4, 14)
            floor = rng.randint(1, total_floors)
            has_elevator = total_floors >= 5 or rng.random() < 0.3
            has_parking = rng.random() < 0.55

        building_age = rng.choices(
            [rng.randint(0, 2), rng.randint(3, 8), rng.randint(9, 30)],
            weights=[0.35, 0.4, 0.25],
        )[0]
        age_mult = 1.05 if building_age <= 2 else (0.9 if building_age > 15 else 1.0)

        has_sea_view = nb.seed.is_coastal and rng.random() < (
            0.55 if floor >= 4 or is_house_type else 0.35
        )
        view_mult = 1.12 if has_sea_view else 1.0

        base_price_per_sqm = rng.uniform(nb.seed.price_per_sqm_min, nb.seed.price_per_sqm_max)
        price = _round_price(area * base_price_per_sqm * price_mult * age_mult * view_mult)

        is_furnished = rng.random() < (0.35 if ptype == PropertyType.STUDIO else 0.18)
        has_balcony = not is_house_type and rng.random() < 0.8

        commission = round(rng.uniform(2.0, 3.5), 2)

        title = f"{_type_label(ptype)} {area}م للبيع في {nb.seed.name_ar} - " f"{bedrooms} غرف"
        description = (
            f"{_type_label(ptype)} مساحته {area} متر في {nb.seed.name_ar}، "
            f"{bedrooms} غرف نوم و{bathrooms} حمام، الدور {floor} من {total_floors}، "
            f"تشطيب {_finishing_label(finishing)}"
            f"{'، إطلالة بحر' if has_sea_view else ''}"
            f"{'، مفروشة' if is_furnished else ''}. "
            f"[بيانات عرض توضيحي (Demo Data) وليست إعلانًا حقيقيًا]"
        )

        records.append(
            RawPropertyRecord(
                title=title,
                description=description,
                location_name_en=nb.seed.name_en,
                property_type=ptype.value,
                price_egp=price,
                area_sqm=area,
                bedrooms=bedrooms,
                bathrooms=bathrooms,
                floor=floor,
                total_floors=total_floors,
                building_age_years=building_age,
                finishing_status=finishing.value,
                has_elevator=has_elevator,
                is_furnished=is_furnished,
                has_sea_view=has_sea_view,
                has_balcony=has_balcony,
                has_parking=has_parking,
                availability=availability.value,
                seller_type=seller_type.value,
                commission_percent=commission,
                is_demo=True,
            )
        )

    return records


def _type_label(ptype: PropertyType) -> str:
    return {
        PropertyType.APARTMENT: "شقة",
        PropertyType.DUPLEX: "دوبلكس",
        PropertyType.PENTHOUSE: "بنتهاوس",
        PropertyType.STUDIO: "استوديو",
        PropertyType.VILLA: "فيلا",
        PropertyType.TOWNHOUSE: "تاون هاوس",
    }[ptype]


def _finishing_label(status: FinishingStatus) -> str:
    return {
        FinishingStatus.SUPER_LUX: "سوبر لوكس",
        FinishingStatus.LUX: "لوكس",
        FinishingStatus.SEMI_FINISHED: "نصف تشطيب",
        FinishingStatus.CORE_AND_SHELL: "على الطوب الأحمر",
        FinishingStatus.NEEDS_RENOVATION: "يحتاج تجديد",
    }[status]


def materialize_properties(
    db: Session,
    rng: random.Random,
    records: list[RawPropertyRecord],
    neighborhoods: list[SeededNeighborhood],
) -> list[Property]:
    """يحوّل RawPropertyRecord إلى صفوف Property فعلية، ويربط location_name_en
    بمعرّف الحي الحقيقي في قاعدة البيانات (مطابقة بالاسم الإنجليزي فقط وقت الـ import)."""
    location_by_name_en = {nb.seed.name_en: nb.location for nb in neighborhoods}
    now = datetime.utcnow()

    properties: list[Property] = []
    for i, rec in enumerate(records, start=1):
        location = location_by_name_en.get(rec.location_name_en)
        if location is None:
            # لا نفترض حي غير موجود — أي مصدر بيانات (CSV/JSON) لازم يستخدم أسماء
            # الأحياء الموجودة فعليًا في قاعدة البيانات.
            raise ValueError(f"Unknown location_name_en in property record: {rec.location_name_en}")

        created_at = now - timedelta(days=rng.randint(0, 240), hours=rng.randint(0, 23))

        prop = Property(
            title=rec.title,
            description=rec.description,
            location_id=location.id,
            property_type=rec.property_type,
            price_egp=rec.price_egp,
            currency="EGP",
            commission_percent=rec.commission_percent,
            area_sqm=rec.area_sqm,
            bedrooms=rec.bedrooms,
            bathrooms=rec.bathrooms,
            floor=rec.floor,
            total_floors=rec.total_floors,
            building_age_years=rec.building_age_years,
            finishing_status=rec.finishing_status,
            has_elevator=rec.has_elevator,
            is_furnished=rec.is_furnished,
            has_sea_view=rec.has_sea_view,
            has_balcony=rec.has_balcony,
            has_parking=rec.has_parking,
            availability=rec.availability,
            seller_type=rec.seller_type,
            photo_placeholder_seed=f"property-{i}",
            is_demo=rec.is_demo,
            demo_public_id=demo_public_id("PROP", i),
            created_at=created_at,
            updated_at=created_at,
        )
        db.add(prop)
        properties.append(prop)

    db.flush()
    return properties
