"""Order and line-item models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from shoplite.models.base import BaseModel


class OrderStatus(StrEnum):
    """Lifecycle states of a ShopLite order."""

    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class LineItem:
    """One product line in an order."""

    product_id: str
    unit_price: float
    quantity: int

    @property
    def subtotal(self) -> float:
        """Return price multiplied by quantity, rounded to cents."""
        return round(self.unit_price * self.quantity, 2)


class Order(BaseModel):
    """A customer order composed of line items."""

    def __init__(
        self,
        user_id: str,
        lines: list[LineItem],
        shipping_address: str,
        *,
        entity_id: str | None = None,
    ) -> None:
        super().__init__(entity_id)
        self.user_id = user_id
        self.lines = list(lines)
        self.shipping_address = shipping_address
        self.status = OrderStatus.PENDING

    @property
    def item_count(self) -> int:
        """Return the total number of units across all lines."""
        return sum(line.quantity for line in self.lines)

    def add_line(self, line: LineItem) -> None:
        """Append one line item to the order."""
        self.lines.append(line)

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable representation of the order."""
        data = super().to_dict()
        data.update(
            {
                "user_id": self.user_id,
                "status": str(self.status),
                "shipping_address": self.shipping_address,
                "lines": [
                    {
                        "product_id": line.product_id,
                        "unit_price": line.unit_price,
                        "quantity": line.quantity,
                    }
                    for line in self.lines
                ],
            }
        )
        return data
