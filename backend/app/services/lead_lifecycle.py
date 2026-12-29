from __future__ import annotations

from app.models.enums import LeadStatus

# Deliberately explicit business transitions. Closed-won is terminal; lost leads may be
# reopened into the active funnel after a new qualification cycle.
ALLOWED_LEAD_TRANSITIONS: dict[str, frozenset[str]] = {
    LeadStatus.NEW.value: frozenset({LeadStatus.CONTACTED.value, LeadStatus.QUALIFIED.value, LeadStatus.VIEWING.value, LeadStatus.NEGOTIATION.value, LeadStatus.CLOSED_LOST.value}),
    LeadStatus.CONTACTED.value: frozenset({LeadStatus.QUALIFIED.value, LeadStatus.VIEWING.value, LeadStatus.NEGOTIATION.value, LeadStatus.CLOSED_LOST.value}),
    LeadStatus.QUALIFIED.value: frozenset({LeadStatus.VIEWING.value, LeadStatus.NEGOTIATION.value, LeadStatus.CLOSED_LOST.value}),
    LeadStatus.VIEWING.value: frozenset({LeadStatus.NEGOTIATION.value, LeadStatus.RESERVATION.value, LeadStatus.CLOSED_LOST.value}),
    LeadStatus.NEGOTIATION.value: frozenset({LeadStatus.RESERVATION.value, LeadStatus.CLOSED_WON.value, LeadStatus.CLOSED_LOST.value}),
    LeadStatus.RESERVATION.value: frozenset({LeadStatus.CLOSED_WON.value, LeadStatus.CLOSED_LOST.value}),
    LeadStatus.CLOSED_WON.value: frozenset(),
    LeadStatus.CLOSED_LOST.value: frozenset({LeadStatus.NEW.value, LeadStatus.CONTACTED.value, LeadStatus.QUALIFIED.value}),
}


def can_transition(current: str, new: str) -> bool:
    return current == new or new in ALLOWED_LEAD_TRANSITIONS.get(current, frozenset())
