from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.main import app
from app.models.agent import Agent
from app.models.conversation import Conversation
from app.models.lead import Lead
from app.models.organization import Organization
from app.models.property import Property
from app.models.enums import LeadSource, LeadStatus, LeadTemperature, PropertyType, FinishingStatus, PropertyAvailability, SellerType
from app.models.user import User
from app.models.location import Location


def test_cross_tenant_resources_are_inaccessible_and_not_editable() -> None:
    suffix = uuid4().hex[:10]
    db = SessionLocal()
    org_a = Organization(name=f"Isolation A {suffix}", slug=f"isolation-a-{suffix}")
    org_b = Organization(name=f"Isolation B {suffix}", slug=f"isolation-b-{suffix}")
    db.add_all([org_a, org_b])
    db.flush()
    agent_a = Agent(organization_id=org_a.id, full_name="Agent A", email=f"a-{suffix}@example.test", phone="+20-DEMO-9001", is_demo=False)
    agent_b = Agent(organization_id=org_b.id, full_name="Agent B", email=f"b-{suffix}@example.test", phone="+20-DEMO-9002", is_demo=False)
    db.add_all([agent_a, agent_b])
    db.flush()
    user_a = User(organization_id=org_a.id, email=f"user-a-{suffix}@example.test", password_hash=hash_password("StrongPass!123"), full_name="User A", role="admin", agent_id=None, is_demo=False)
    user_b = User(organization_id=org_b.id, email=f"user-b-{suffix}@example.test", password_hash=hash_password("StrongPass!123"), full_name="User B", role="admin", agent_id=None, is_demo=False)
    db.add_all([user_a, user_b])
    location = db.query(Location).filter(Location.level == "neighborhood").first()
    assert location is not None
    db.flush()
    property_b = Property(
        organization_id=org_b.id, title="Private B", description="private", location_id=location.id,
        property_type=PropertyType.APARTMENT.value, price_egp=3_000_000, currency="EGP", commission_percent=2.5,
        area_sqm=120, bedrooms=3, bathrooms=2, floor=2, total_floors=6, building_age_years=5,
        finishing_status=FinishingStatus.LUX.value, has_elevator=True, is_furnished=False, has_sea_view=False,
        has_balcony=True, has_parking=True, availability=PropertyAvailability.AVAILABLE.value, seller_type=SellerType.OWNER.value,
        is_demo=False,
    )
    lead_b = Lead(
        organization_id=org_b.id, name="Private Lead B", phone="+20-DEMO-9003", source=LeadSource.WEBSITE.value,
        budget_min_egp=1_000_000, budget_max_egp=4_000_000, preferred_location_ids=[], preferred_property_type=None,
        purpose="living", purchase_timeline_days=30, status=LeadStatus.NEW.value, lead_score=15,
        lead_temperature=LeadTemperature.COLD.value, assigned_agent_id=agent_b.id, is_demo=False,
    )
    db.add_all([property_b, lead_b])
    db.flush()
    conversation_b = Conversation(organization_id=org_b.id, lead_id=lead_b.id, agent_id=agent_b.id, channel="whatsapp", is_demo=False)
    db.add(conversation_b)
    db.commit()
    property_b_id, lead_b_id, conversation_b_id = property_b.id, lead_b.id, conversation_b.id
    db.close()

    client = TestClient(app)
    login = client.post("/api/auth/login", json={"email": user_a.email, "password": "StrongPass!123"})
    assert login.status_code == 200, login.text

    assert client.get(f"/api/properties/{property_b_id}").status_code == 404
    assert client.patch(f"/api/properties/{property_b_id}", json={"price_egp": 1}).status_code == 404
    assert client.get(f"/api/leads/{lead_b_id}").status_code == 404
    assert client.get(f"/api/conversations/{conversation_b_id}").status_code == 404
    assert client.get("/api/agents").json()
    assert all(row["id"] != agent_b.id for row in client.get("/api/agents").json())

    cleanup = SessionLocal()
    cleanup.query(Organization).filter(Organization.id.in_([org_a.id, org_b.id])).delete(synchronize_session=False)
    cleanup.commit()
    cleanup.close()
