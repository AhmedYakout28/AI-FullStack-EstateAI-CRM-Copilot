from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.location import Location
from app.schemas.location import LocationOut

router = APIRouter(prefix="/api/locations", tags=["locations"])


@router.get("", response_model=list[LocationOut])
def list_locations(db: Session = Depends(get_db)) -> list[Location]:
    """يرجّع كل المواقع (مناطق + أحياء) — تُستخدم لتعبئة الفلاتر في الواجهة.
    لا توجد أسماء أحياء مكتوبة هنا؛ كل شيء يُقرأ من قاعدة البيانات."""
    stmt = select(Location).where(Location.is_active).order_by(Location.level, Location.name_en)
    return list(db.scalars(stmt).all())
