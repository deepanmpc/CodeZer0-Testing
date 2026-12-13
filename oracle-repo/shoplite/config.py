"""Application configuration for the ShopLite demo backend."""

from __future__ import annotations

APP_NAME = "ShopLite"
DEFAULT_CURRENCY = "EUR"
TAX_RATE = 0.0825
SHIPPING_FLAT_FEE = 4.95
FREE_SHIPPING_THRESHOLD = 75.0
LOW_STOCK_THRESHOLD = 5
LOG_LEVEL = "INFO"


def describe_environment() -> dict[str, object]:
    """Return the active configuration as a plain dictionary."""
    return {
        "app_name": APP_NAME,
        "currency": DEFAULT_CURRENCY,
        "tax_rate": TAX_RATE,
        "shipping_flat_fee": SHIPPING_FLAT_FEE,
        "free_shipping_threshold": FREE_SHIPPING_THRESHOLD,
    }
