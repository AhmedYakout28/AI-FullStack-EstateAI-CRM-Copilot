from datetime import datetime, timedelta

from app.models.enums import LeadStatus, LeadTemperature
from app.services.lead_scoring import score_lead


def test_new_lead_is_cold_or_warm_never_hot_by_default():
    now = datetime.utcnow()
    result = score_lead(
        status=LeadStatus.NEW,
        purchase_timeline_days=120,
        now=now,
        last_contact_at=None,
        next_follow_up_at=now + timedelta(days=3),
    )
    assert result.temperature in (LeadTemperature.COLD, LeadTemperature.WARM)
    assert 0 <= result.score <= 100


def test_negotiation_with_recent_contact_and_urgent_timeline_is_hot():
    now = datetime.utcnow()
    result = score_lead(
        status=LeadStatus.NEGOTIATION,
        purchase_timeline_days=10,
        now=now,
        last_contact_at=now - timedelta(days=1),
        next_follow_up_at=now + timedelta(days=2),
    )
    assert result.temperature == LeadTemperature.HOT
    assert result.score >= 70


def test_overdue_followup_lowers_score():
    now = datetime.utcnow()
    base_kwargs = dict(
        status=LeadStatus.QUALIFIED,
        purchase_timeline_days=90,
        now=now,
        last_contact_at=now - timedelta(days=20),
    )
    on_time = score_lead(**base_kwargs, next_follow_up_at=now + timedelta(days=2))
    overdue = score_lead(**base_kwargs, next_follow_up_at=now - timedelta(days=5))
    assert overdue.score < on_time.score


def test_closed_lost_is_never_hot():
    now = datetime.utcnow()
    result = score_lead(
        status=LeadStatus.CLOSED_LOST,
        purchase_timeline_days=30,
        now=now,
        last_contact_at=now - timedelta(days=1),
        next_follow_up_at=None,
    )
    assert result.temperature != LeadTemperature.HOT
    assert result.score <= 20


def test_reasons_are_never_empty():
    now = datetime.utcnow()
    result = score_lead(
        status=LeadStatus.VIEWING,
        purchase_timeline_days=45,
        now=now,
        last_contact_at=now - timedelta(days=5),
        next_follow_up_at=now + timedelta(days=1),
    )
    assert len(result.reasons) > 0
