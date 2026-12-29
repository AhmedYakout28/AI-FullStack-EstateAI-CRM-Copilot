from app.services.lead_lifecycle import can_transition


def test_lead_lifecycle_allows_normal_forward_progression():
    assert can_transition("new", "contacted")
    assert can_transition("contacted", "qualified")
    assert can_transition("qualified", "viewing")
    assert can_transition("viewing", "negotiation")
    assert can_transition("negotiation", "closed_won")


def test_lead_lifecycle_rejects_invalid_terminal_or_backward_transition():
    assert not can_transition("closed_won", "new")
    assert not can_transition("new", "closed_won")
    assert not can_transition("negotiation", "new")


def test_lost_lead_can_be_reopened_for_requalification():
    assert can_transition("closed_lost", "new")
    assert can_transition("closed_lost", "qualified")
