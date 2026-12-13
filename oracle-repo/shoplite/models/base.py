"""Shared base model for ShopLite entities."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


def _utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class BaseModel:
    """Minimal entity base with an identifier and a creation timestamp."""

    def __init__(self, entity_id: str | None = None) -> None:
        self.entity_id = entity_id or uuid4().hex
        self.created_at = _utc_now()

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly representation of the entity."""
        return {
            "id": self.entity_id,
            "created_at": self.created_at.isoformat(),
        }

    def describe(self) -> str:
        """Return a short human-readable description of the entity."""
        return f"{type(self).__name__}({self.entity_id[:8]})"
