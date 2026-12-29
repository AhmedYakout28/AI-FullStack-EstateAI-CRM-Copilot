"""
PropertyDataSource: واجهة موحّدة لأي مصدر بيانات عقارات (Interface).

الهدف: الـ CRM ونظام الـ AI matching ما يهمهمش منين جايه بيانات العقارات — من مولّد
صناعي، ملف CSV، ملف JSON، أو مستقبلًا API خارجي مرخّص. كل ما عليك هو تنفيذ
`PropertyDataSource` جديد وتسجيله، بدون تعديل أي كود تاني في الـ CRM.

القاعدة الصارمة: أي مصدر خارجي (API/scraping) يجب أن يحترم شروط الاستخدام الخاصة
بالمصدر (لا تجاوز لـ robots.txt، لا التفاف على المصادقة أو الحماية). لا يوجد حاليًا
أي اتصال فعلي بمصادر خارجية — فقط `SyntheticPropertySource` مفعّل في الديمو.
"""

from __future__ import annotations

import csv
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class RawPropertyRecord:
    """تمثيل خام موحّد لعقار قادم من أي مصدر، قبل تحويله لنموذج SQLAlchemy."""

    title: str
    description: str
    location_name_en: str  # يُطابَق مع جدول locations بالاسم الإنجليزي
    property_type: str
    price_egp: int
    area_sqm: int
    bedrooms: int
    bathrooms: int
    floor: int = 0
    total_floors: int = 1
    building_age_years: int = 0
    finishing_status: str = "lux"
    has_elevator: bool = False
    is_furnished: bool = False
    has_sea_view: bool = False
    has_balcony: bool = False
    has_parking: bool = False
    availability: str = "available"
    seller_type: str = "owner"
    commission_percent: float = 2.5
    is_demo: bool = True
    extra: dict[str, Any] = field(default_factory=dict)


class PropertyDataSource(ABC):
    """كل مصدر بيانات عقارات لازم ينفّذ هذه الواجهة."""

    @abstractmethod
    def fetch(self) -> list[RawPropertyRecord]:
        """يرجّع قائمة عقارات خام. لا يلمس قاعدة البيانات مباشرة."""
        raise NotImplementedError


class SyntheticPropertySource(PropertyDataSource):
    """
    مصدر بيانات صناعي بالكامل — المصدر الافتراضي والوحيد المفعّل في نسخة الديمو.
    يُستخدم مولّد منفصل (generators.py) فعليًا؛ هذا الكلاس موجود للحفاظ على
    الواجهة الموحّدة إذا احتجنا نستدعي التوليد الصناعي كـ "مصدر بيانات" قياسي.
    """

    def __init__(self, records: list[RawPropertyRecord]):
        self._records = records

    def fetch(self) -> list[RawPropertyRecord]:
        return self._records


class CSVPropertySource(PropertyDataSource):
    """
    استيراد عقارات من ملف CSV. الأعمدة المتوقعة تطابق حقول RawPropertyRecord.
    مفيد لو المستخدم عنده قائمة عقارات حقيقية جاهزة يحب يستوردها بدل الديمو.
    """

    REQUIRED_COLUMNS = {
        "title",
        "description",
        "location_name_en",
        "property_type",
        "price_egp",
        "area_sqm",
        "bedrooms",
        "bathrooms",
    }

    def __init__(self, csv_path: str | Path):
        self.csv_path = Path(csv_path)

    def fetch(self) -> list[RawPropertyRecord]:
        if not self.csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.csv_path}")

        records: list[RawPropertyRecord] = []
        with open(self.csv_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            missing = self.REQUIRED_COLUMNS - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f"CSV missing required columns: {sorted(missing)}")

            for row in reader:
                records.append(
                    RawPropertyRecord(
                        title=row["title"],
                        description=row.get("description", ""),
                        location_name_en=row["location_name_en"],
                        property_type=row["property_type"],
                        price_egp=int(row["price_egp"]),
                        area_sqm=int(row["area_sqm"]),
                        bedrooms=int(row["bedrooms"]),
                        bathrooms=int(row["bathrooms"]),
                        floor=int(row.get("floor", 0) or 0),
                        total_floors=int(row.get("total_floors", 1) or 1),
                        building_age_years=int(row.get("building_age_years", 0) or 0),
                        finishing_status=row.get("finishing_status", "lux"),
                        has_elevator=_to_bool(row.get("has_elevator")),
                        is_furnished=_to_bool(row.get("is_furnished")),
                        has_sea_view=_to_bool(row.get("has_sea_view")),
                        has_balcony=_to_bool(row.get("has_balcony")),
                        has_parking=_to_bool(row.get("has_parking")),
                        availability=row.get("availability", "available"),
                        seller_type=row.get("seller_type", "owner"),
                        commission_percent=float(row.get("commission_percent", 2.5) or 2.5),
                        is_demo=_to_bool(row.get("is_demo", "false")),
                    )
                )
        return records


class JSONPropertySource(PropertyDataSource):
    """استيراد عقارات من ملف JSON — قائمة كائنات تطابق حقول RawPropertyRecord."""

    def __init__(self, json_path: str | Path):
        self.json_path = Path(json_path)

    def fetch(self) -> list[RawPropertyRecord]:
        if not self.json_path.exists():
            raise FileNotFoundError(f"JSON file not found: {self.json_path}")

        with open(self.json_path, encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, list):
            raise ValueError("JSON property source must be a list of objects")

        return [RawPropertyRecord(**item) for item in data]


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


# ملاحظة معمارية: لإضافة مصدر مرخّص/API مستقبلًا (مثلًا FutureLicensedFeedSource)،
# ينفَّذ نفس PropertyDataSource ويُمرَّر لنفس دالة الـ import في seed.py — بدون أي
# تعديل على نماذج قاعدة البيانات أو منطق الـ CRM أو الـ AI matching.
