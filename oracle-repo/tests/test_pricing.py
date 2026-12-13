"""Tests for pricing helpers."""

from shoplite.models.order import LineItem
from shoplite.services import pricing


def test_calculate_total_uses_demo_default_tax() -> None:
    items = [LineItem("sku-1", 10.0, 2)]
    assert pricing.calculate_total(items) == 21.4


def test_calculate_total_accepts_explicit_rate() -> None:
    items = [LineItem("sku-1", 100.0, 1)]
    assert pricing.calculate_total(items, tax_rate=0.0) == 100.0


def test_tax_breakdown_returns_subtotal_and_tax_mapping() -> None:
    result = pricing.tax_breakdown(100.0)
    assert result == {"subtotal": 100.0, "tax": 8.25}
