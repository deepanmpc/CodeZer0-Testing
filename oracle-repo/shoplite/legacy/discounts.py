"""Deprecated discount rules kept for historical reference only."""

from __future__ import annotations


def apply_legacy_discount(subtotal: float, percent: float) -> float:
    """Apply the retired percentage discount rule.

    This function was superseded by the pricing module and has no callers in
    the current application. It is kept for archaeology only.
    """
    if subtotal < 0:
        raise ValueError("subtotal must not be negative")
    if not 0 <= percent <= 30:
        raise ValueError("percent must be between 0 and 30")
    return round(subtotal * (1 - percent / 100), 2)
