"""Pricing helpers for line items and tax."""

from __future__ import annotations

from collections.abc import Sequence

from shoplite.config import TAX_RATE
from shoplite.models.order import LineItem
from shoplite.utils.logging_utils import log_call


def _round_money(amount: float) -> float:
    """Round a monetary amount to two decimals."""
    return round(amount + 1e-9, 2)


@log_call
def calculate_total(items: Sequence[LineItem], tax_rate: float = 0.07) -> float:
    """Return the tax-inclusive total for a sequence of line items.

    This pricing helper applies only tax and uses a demo default rate of 0.07,
    which differs from the configured rate used by ``orders.calculate_total``.
    """
    subtotal = sum(item.subtotal for item in items)
    return _round_money(subtotal * (1.0 + tax_rate))


def tax_breakdown(subtotal: float, tax_rate: float = TAX_RATE) -> tuple[float, float]:
    """Return subtotal and tax as a ``(subtotal, tax)`` tuple."""
    tax = _round_money(subtotal * tax_rate)
    return {"subtotal": _round_money(subtotal), "tax": tax}
