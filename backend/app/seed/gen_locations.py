"""
تعبئة جدول locations (zone -> neighborhood) من المصدر الوحيد ALEXANDRIA_ZONES.
هذا المكان الوحيد اللي بيربط بيانات الأحياء الخام (locations_data.py) بقاعدة البيانات؛
أي كود آخر بعد كده يستعلم من جدول locations بمعرّفاته (location_id)، مش بالاسم.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.location import Location
from app.seed.locations_data import ALEXANDRIA_ZONES, NeighborhoodSeed


@dataclass(frozen=True)
class SeededNeighborhood:
    """حي بعد إدخاله في قاعدة البيانات + سعر المتر المرجعي المستخدم في توليد العقارات."""

    location: Location
    seed: NeighborhoodSeed


def seed_locations(db: Session) -> list[SeededNeighborhood]:
    """يُنشئ كل الأحياء + المناطق الأب، ويرجّع قائمة الأحياء (neighborhoods) فقط
    لأن العقارات بتتربط بحي مباشرة، مش بمنطقة عامة."""
    neighborhoods: list[SeededNeighborhood] = []

    for zone in ALEXANDRIA_ZONES:
        zone_row = db.scalar(
            select(Location).where(
                Location.name_en == zone.name_en,
                Location.level == "zone",
                Location.parent_id.is_(None),
            )
        )
        if zone_row is None:
            zone_row = Location(
                name_ar=zone.name_ar,
                name_en=zone.name_en,
                parent_id=None,
                level="zone",
                is_coastal=any(n.is_coastal for n in zone.neighborhoods),
                is_active=True,
            )
            db.add(zone_row)
            db.flush()

        for nb in zone.neighborhoods:
            nb_row = db.scalar(
                select(Location).where(
                    Location.name_en == nb.name_en,
                    Location.level == "neighborhood",
                    Location.parent_id == zone_row.id,
                )
            )
            if nb_row is None:
                nb_row = Location(
                    name_ar=nb.name_ar,
                    name_en=nb.name_en,
                    parent_id=zone_row.id,
                    level="neighborhood",
                    is_coastal=nb.is_coastal,
                    is_active=True,
                )
                db.add(nb_row)
                db.flush()
            neighborhoods.append(SeededNeighborhood(location=nb_row, seed=nb))

    return neighborhoods
