"""Tests for core utilities."""

from src.core.utils import truncate
from src.core.enums import Side, SignalType, OrderType


def test_truncate_basic():
    assert truncate(3.14159, 2) == "3.14"
    assert truncate(3.14159, 4) == "3.1415"
    assert truncate(3.14159, 0) == "3.0"


def test_truncate_floors_not_rounds():
    """truncate should floor, not round."""
    assert truncate(3.999, 2) == "3.99"
    assert truncate(0.0099, 2) == "0.0"


def test_truncate_zero():
    assert truncate(0, 4) == "0.0"


def test_enums():
    assert Side.BUY.value == "buy"
    assert Side.SELL.value == "sell"
    assert SignalType.HOLD.value == "hold"
    assert OrderType.MARKET.value == "market"
