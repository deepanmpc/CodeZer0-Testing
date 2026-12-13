"""Tests for input validation."""

import pytest

from shoplite.utils.validators import (
    ValidationError,
    validate_email,
    validate_postal_code,
    validate_quantity,
)


def test_validate_email_normalizes_case_and_whitespace() -> None:
    assert validate_email(" USER@Example.com ") == "user@example.com"


@pytest.mark.parametrize("value", ["", "nope", "a@b", "a b@example.com"])
def test_validate_email_rejects_invalid_values(value: str) -> None:
    with pytest.raises(ValidationError):
        validate_email(value)


def test_validate_quantity_rejects_bool_and_zero() -> None:
    with pytest.raises(ValidationError):
        validate_quantity(True)
    with pytest.raises(ValidationError):
        validate_quantity(0)
    assert validate_quantity(3) == 3


def test_validate_postal_code() -> None:
    assert validate_postal_code("10115") == "10115"
    with pytest.raises(ValidationError):
        validate_postal_code("1011")
