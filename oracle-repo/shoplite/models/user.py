"""Customer account models."""

from __future__ import annotations

from typing import Any

from shoplite.models.base import BaseModel
from shoplite.utils.validators import validate_email


class User(BaseModel):
    """A registered ShopLite customer."""

    def __init__(
        self,
        email: str,
        full_name: str,
        *,
        is_active: bool = True,
        entity_id: str | None = None,
    ) -> None:
        super().__init__(entity_id)
        self.email = validate_email(email)
        self.full_name = full_name.strip()
        self.is_active = is_active

    def deactivate(self) -> None:
        """Mark the customer account as inactive."""
        self.is_active = False

    def is_admin(self) -> bool:
        """Return False because a plain user has no staff permissions."""
        return False

    def display_name(self) -> str:
        """Return the name shown in the interface."""
        return self.full_name or self.email.split("@")[0]

    def to_dict(self) -> dict[str, Any]:
        """Return the customer fields for serialization."""
        data = super().to_dict()
        data.update(
            {
                "email": self.email,
                "full_name": self.full_name,
                "is_active": self.is_active,
            }
        )
        return data


class AdminUser(User):
    """A customer account that also holds staff permissions."""

    permissions: tuple[str, ...] = ("orders:read", "orders:write")

    def is_admin(self) -> bool:
        """Return True because this account belongs to staff."""
        return True

    def grant(self, permission: str) -> None:
        """Grant one additional permission to the account."""
        if permission not in self.permissions:
            self.permissions = (*self.permissions, permission)

    def can(self, permission: str) -> bool:
        """Return True when the account holds the requested permission."""
        return permission in self.permissions
