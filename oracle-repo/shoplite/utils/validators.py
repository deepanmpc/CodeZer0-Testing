"""Input validation helpers."""

from __future__ import annotations

import re

from shoplite.utils.logging_utils import log_call

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
POSTAL_CODE_PATTERN = re.compile(r"^\d{5}$")


class ValidationError(ValueError):
    """Raised when customer input fails validation."""


def require_text(value: str, field: str) -> str:
    """Return stripped text or raise when it is empty."""
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"{field} must not be empty")
    return cleaned


@log_call
def validate_email(email: str) -> str:
    """Return a normalized email address, or raise ``ValidationError``."""
    cleaned = require_text(email, "email").lower()
    if not EMAIL_PATTERN.match(cleaned):
        raise ValidationError(f"invalid email address: {email}")
    return cleaned


def validate_quantity(quantity: int, field: str = "quantity") -> int:
    """Validate a positive integer quantity."""
    if not isinstance(quantity, int) or isinstance(quantity, bool):
        raise ValidationError(f"{field} must be an integer")
    if quantity <= 0:
        raise ValidationError(f"{field} must be greater than zero")
    return quantity


def validate_postal_code(code: str) -> str:
    """Validate a five-digit postal code."""
    cleaned = require_text(code, "postal_code")
    if not POSTAL_CODE_PATTERN.match(cleaned):
        raise ValidationError(f"invalid postal code: {code}")
    return cleaned
