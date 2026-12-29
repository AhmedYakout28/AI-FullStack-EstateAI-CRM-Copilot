"""
اختبارات فعلية على قاعدة البيانات (تحتاج Postgres شغّال ومتاح عبر DATABASE_URL في البيئة).
تُشغَّل ضمن CI/التطوير المحلي بعد تطبيق الهجرات (alembic upgrade head).
"""

import pytest
from app.db.database import SessionLocal, engine
from app.models import Agent, Lead, Location, Property
from app.models.enums import LeadSource, LeadStatus, PropertyType
from sqlalchemy import text
from sqlalchemy.orm import Session


@pytest.fixture()
def db() -> Session:
    session = SessionLocal()
    try:
        yield session
    finally:
        # تنظيف أي بيانات أنشأها الاختبار حتى لا تتراكم بين التشغيلات
        session.rollback()
        session.close()


def test_database_is_reachable():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.scalar() == 1


def test_location_hierarchy(db: Session):
    zone = Location(name_ar="وسط الإسكندرية", name_en="Central Alexandria", level="zone")
    db.add(zone)
    db.flush()

    neighborhood = Location(
        name_ar="سموحة",
        name_en="Smouha",
        level="neighborhood",
        parent_id=zone.id,
        is_coastal=False,
    )
    db.add(neighborhood)
    db.flush()

    assert neighborhood.parent_id == zone.id
    assert neighborhood.parent.name_en == "Central Alexandria"


def test_property_linked_to_location(db: Session):
    location = Location(name_ar="سيدي جابر", name_en="Sidi Gaber", level="neighborhood")
    db.add(location)
    db.flush()

    prop = Property(
        title="شقة 150م في سيدي جابر",
        description="ديمو فقط",
        location_id=location.id,
        property_type=PropertyType.APARTMENT.value,
        price_egp=4_500_000,
        area_sqm=150,
        bedrooms=3,
        bathrooms=2,
        is_demo=True,
    )
    db.add(prop)
    db.flush()

    assert prop.id is not None
    assert prop.location.name_en == "Sidi Gaber"


def test_lead_agent_relationship(db: Session):
    agent = Agent(full_name="Demo Agent", email="demo.agent001@example.com", phone="+20-DEMO-0001")
    db.add(agent)
    db.flush()

    lead = Lead(
        name="Demo Client",
        email="demo.client001@example.com",
        phone="+20-DEMO-0002",
        source=LeadSource.WEBSITE.value,
        budget_min_egp=3_000_000,
        budget_max_egp=5_000_000,
        status=LeadStatus.NEW.value,
        assigned_agent_id=agent.id,
    )
    db.add(lead)
    db.flush()

    assert lead.assigned_agent.full_name == "Demo Agent"


def test_no_orphan_foreign_keys_possible(db: Session):
    """التأكد أن قيد الـ FK فعليًا مفعّل ويمنع بيانات يتيمة (orphan)."""
    from sqlalchemy.exc import IntegrityError

    bad_property = Property(
        title="عقار بموقع غير موجود",
        description="",
        location_id=999_999,  # موقع غير موجود عمدًا
        property_type=PropertyType.APARTMENT.value,
        price_egp=1_000_000,
        area_sqm=100,
        bedrooms=2,
        bathrooms=1,
    )
    db.add(bad_property)
    with pytest.raises(IntegrityError):
        db.flush()
