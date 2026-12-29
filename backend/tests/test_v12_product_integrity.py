"""Regression tests for V12 product-foundation contracts.
These tests intentionally focus on business invariants rather than deployment concerns.
"""
import pytest


def test_deal_closed_won_requires_price():
    from app.api.deals import _validate_business
    from app.models.enums import DealStage
    with pytest.raises(Exception):
        _validate_business(DealStage.CLOSED_WON.value, None, None, None)


def test_deal_closed_lost_requires_reason():
    from app.api.deals import _validate_business
    from app.models.enums import DealStage
    with pytest.raises(Exception):
        _validate_business(DealStage.CLOSED_LOST.value, 100, 5, None)


def test_deal_commission_cannot_exceed_price():
    from app.api.deals import _validate_business
    from app.models.enums import DealStage
    with pytest.raises(Exception):
        _validate_business(DealStage.CONTRACT.value, 100, 101, None)
