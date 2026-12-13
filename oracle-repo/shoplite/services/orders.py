"""Order lifecycle services for the ShopLite demo store.

The module centralizes order validation, totals, status transitions and the
small in-memory workflow used by the demo API. A second ``calculate_total``
also exists in ``shoplite.services.pricing``; this one operates on ``Order``
objects, applies the configured tax rate and includes shipping by default.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from shoplite.config import FREE_SHIPPING_THRESHOLD, SHIPPING_FLAT_FEE, TAX_RATE
from shoplite.db import InMemoryDatabase
from shoplite.models.order import LineItem, Order, OrderStatus
from shoplite.models.user import User
from shoplite.services import notifications
from shoplite.utils.logging_utils import log_call
from shoplite.utils.validators import ValidationError, validate_email, validate_quantity

MAX_LINE_QUANTITY = 12

ALLOWED_TRANSITIONS: dict[OrderStatus, tuple[OrderStatus, ...]] = {
    OrderStatus.PENDING: (OrderStatus.PAID, OrderStatus.CANCELLED),
    OrderStatus.PAID: (OrderStatus.SHIPPED, OrderStatus.CANCELLED),
    OrderStatus.SHIPPED: (OrderStatus.DELIVERED,),
    OrderStatus.DELIVERED: (),
    OrderStatus.CANCELLED: (),
}

DISCOUNT_CODES: dict[str, float] = {"SAVE10": 0.10, "WELCOME5": 0.05}


class OrderError(ValueError):
    """Base class for recoverable order errors."""


class OrderNotFoundError(OrderError):
    """Raised when an order id is unknown."""


class InvalidStatusTransition(OrderError):
    """Raised when a status change does not follow the lifecycle."""


@dataclass(frozen=True, slots=True)
class OrderSummary:
    """Compact view of one order for reports and tables."""

    order_id: str
    user_id: str
    status: str
    item_count: int
    subtotal: float
    shipping: float
    total: float


def calculate_shipping(subtotal: float) -> float:
    """Return shipping cost: flat fee unless free shipping applies."""
    if subtotal >= FREE_SHIPPING_THRESHOLD:
        return 0.0
    return SHIPPING_FLAT_FEE


def order_subtotal(order: Order) -> float:
    """Return the sum of all line subtotals, rounded to cents."""
    return round(sum(line.subtotal for line in order.lines), 2)


def calculate_total(order: Order, include_shipping: bool = True) -> float:
    """Return the order total with configured tax and optional shipping.

    The configured ``TAX_RATE`` is used here, unlike the literal 0.07 default
    in ``shoplite.services.pricing.calculate_total``.
    """
    subtotal = order_subtotal(order)
    tax = round(subtotal * TAX_RATE, 2)
    total = subtotal + tax
    if include_shipping:
        total += calculate_shipping(subtotal)
    return round(total, 2)


def discount_for(code: str) -> float:
    """Return the discount fraction for a known code, or zero."""
    return DISCOUNT_CODES.get(code.strip().upper(), 0.0)


def make_line_validator(max_quantity: int = MAX_LINE_QUANTITY) -> Callable[[LineItem], None]:
    """Build a reusable line validator from nested closures.

    The returned ``validate`` function closes over ``max_quantity`` and a
    ``seen`` set. Every validation call defines a short-lived ``remember``
    closure that records the product id that passed.
    """
    seen: set[str] = set()

    def validate(line: LineItem) -> None:
        quantity = validate_quantity(line.quantity)
        if quantity > max_quantity:
            raise ValidationError(
                f"quantity {quantity} exceeds the per-line limit {max_quantity}"
            )
        if line.unit_price <= 0:
            raise ValidationError("unit_price must be greater than zero")

        def remember() -> None:
            seen.add(line.product_id)

        remember()

    return validate


def validate_lines(
    lines: Iterable[LineItem],
    max_quantity: int = MAX_LINE_QUANTITY,
) -> list[LineItem]:
    """Validate and materialize order lines, rejecting empty orders."""
    materialized = list(lines)
    if not materialized:
        raise ValidationError("an order needs at least one line item")
    validator = make_line_validator(max_quantity)
    for line in materialized:
        validator(line)
    return materialized


def merge_duplicate_lines(lines: Iterable[LineItem]) -> list[LineItem]:
    """Combine lines that share a product id, summing their quantities."""
    merged: dict[str, LineItem] = {}
    for line in lines:
        existing = merged.get(line.product_id)
        if existing is None:
            merged[line.product_id] = line
            continue
        if existing.unit_price != line.unit_price:
            raise ValidationError(
                f"conflicting unit prices for product {line.product_id}"
            )
        merged[line.product_id] = LineItem(
            product_id=line.product_id,
            unit_price=existing.unit_price,
            quantity=existing.quantity + line.quantity,
        )
    return list(merged.values())


def estimate_delivery(created_at: datetime, business_days: int = 3) -> datetime:
    """Return an estimated delivery moment, skipping weekends."""
    if business_days < 0:
        raise ValueError("business_days must not be negative")
    current = created_at
    remaining = business_days
    while remaining > 0:
        current += timedelta(days=1)
        if current.weekday() < 5:
            remaining -= 1
    return current


def order_age_days(order: Order, now: datetime | None = None) -> int:
    """Return whole days elapsed since the order was created."""
    reference = now or datetime.now(order.created_at.tzinfo)
    return max((reference - order.created_at).days, 0)


def is_overdue(order: Order, threshold_days: int = 7) -> bool:
    """Return True when an open order is older than the threshold."""
    if order.status in {OrderStatus.DELIVERED, OrderStatus.CANCELLED}:
        return False
    return order_age_days(order) > threshold_days


def summarize(order: Order) -> OrderSummary:
    """Build a summary with subtotal, shipping and grand total."""
    subtotal = order_subtotal(order)
    return OrderSummary(
        order_id=order.entity_id,
        user_id=order.user_id,
        status=str(order.status),
        item_count=order.item_count,
        subtotal=subtotal,
        shipping=calculate_shipping(subtotal),
        total=calculate_total(order),
    )


def status_counts(orders: Iterable[Order]) -> dict[str, int]:
    """Count orders per status using ``collections.Counter``."""
    counts = Counter(str(order.status) for order in orders)
    return dict(counts)


def describe_order(order: Order) -> str:
    """Return a one-line description for logs and support replies."""
    total = calculate_total(order)
    return (
        f"order {order.entity_id[:8]} for user {order.user_id[:8]} "
        f"({order.item_count} items, {total:.2f})"
    )


def format_money(amount: float) -> str:
    """Format a monetary amount with two decimals."""
    return f"{amount:.2f}"


def average_order_value(orders: Iterable[Order]) -> float:
    """Return the mean grand total of the provided orders, or 0.0."""
    totals = [calculate_total(order) for order in orders]
    if not totals:
        return 0.0
    return round(sum(totals) / len(totals), 2)


def orders_between(
    orders: Iterable[Order],
    start: datetime,
    end: datetime,
) -> list[Order]:
    """Return orders created inside the half-open interval [start, end)."""
    if end < start:
        raise ValueError("end must not precede start")
    return [order for order in orders if start <= order.created_at < end]


def group_by_status(orders: Iterable[Order]) -> dict[str, list[Order]]:
    """Group orders by status while preserving creation order."""
    grouped: dict[str, list[Order]] = {}
    for order in sorted(orders, key=lambda item: item.created_at):
        grouped.setdefault(str(order.status), []).append(order)
    return grouped


def next_statuses(order: Order) -> tuple[OrderStatus, ...]:
    """Return every status a valid transition may target."""
    return ALLOWED_TRANSITIONS[order.status]


def line_quantities(order: Order) -> dict[str, int]:
    """Return the total quantity per product id for one order."""
    quantities: dict[str, int] = {}
    for line in order.lines:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity
    return quantities


class OrderService:
    """Application service coordinating orders and the in-memory database."""

    def __init__(self, database: InMemoryDatabase) -> None:
        """Store the database dependency used by every operation."""
        self.database = database

    @log_call
    def create_order(
        self,
        user: User,
        lines: Iterable[LineItem],
        shipping_address: str,
    ) -> Order:
        """Validate input, persist a pending order and return it."""
        normalized_email = validate_email(user.email)
        registered = self.database.find_user_by_email(normalized_email)
        if registered is None:
            raise OrderError("user must be registered before placing an order")
        address = shipping_address.strip()
        if not address:
            raise ValidationError("shipping_address must not be empty")
        cleaned_lines = validate_lines(merge_duplicate_lines(lines))
        order = Order(
            user_id=user.entity_id,
            lines=cleaned_lines,
            shipping_address=address,
        )
        return self.database.add_order(order)

    def get_order(self, order_id: str) -> Order:
        """Return a stored order or raise ``OrderNotFoundError``."""
        try:
            return self.database.get_order(order_id)
        except KeyError as exc:
            raise OrderNotFoundError(f"order not found: {order_id}") from exc

    def list_orders_for_user(self, user_id: str) -> list[Order]:
        """Return the orders that belong to one user."""
        return self.database.orders_for_user(user_id)

    def summarize_order(self, order_id: str) -> OrderSummary:
        """Return the compact summary for one order."""
        return summarize(self.get_order(order_id))

    def count_statuses(self) -> dict[str, int]:
        """Return order counts grouped by status."""
        return status_counts(self.database.list_orders())

    def overdue_orders(self, threshold_days: int = 7) -> list[Order]:
        """Return open orders older than the threshold."""
        return [
            order
            for order in self.database.list_orders()
            if is_overdue(order, threshold_days)
        ]

    def average_total(self) -> float:
        """Return the mean grand total across stored orders."""
        return average_order_value(self.database.list_orders())

    def largest_order(self) -> Order | None:
        """Return the stored order with the highest grand total."""
        orders = self.database.list_orders()
        if not orders:
            return None
        return max(orders, key=calculate_total)

    def group_orders(self) -> dict[str, list[Order]]:
        """Return stored orders grouped by status."""
        return group_by_status(self.database.list_orders())

    def bulk_create(
        self,
        user: User,
        payloads: Iterable[dict[str, Any]],
    ) -> list[Order]:
        """Create several orders for one user from simple payloads."""
        created: list[Order] = []
        for payload in payloads:
            raw_lines = payload.get("lines", [])
            lines = [
                LineItem(
                    product_id=str(raw["product_id"]),
                    unit_price=float(raw["unit_price"]),
                    quantity=int(raw["quantity"]),
                )
                for raw in raw_lines
                if isinstance(raw, dict)
            ]
            created.append(
                self.create_order(
                    user,
                    lines,
                    str(payload.get("shipping_address", "")),
                )
            )
        return created

    def confirmation_for(self, order: Order) -> notifications.Notification:
        """Build the confirmation notification for an order."""
        user = self.database.get_user(order.user_id)
        return notifications.build_order_confirmation(
            user.email,
            order.entity_id,
            calculate_total(order),
        )

    def send_confirmation(self, order_id: str) -> str:
        """Simulate sending the order confirmation and return the reference."""
        order = self.get_order(order_id)
        return notifications.send(self.confirmation_for(order))

    def apply_discount(self, order_id: str, code: str) -> float:
        """Return the grand total after applying a discount code."""
        order = self.get_order(order_id)
        fraction = discount_for(code)
        return round(calculate_total(order) * (1.0 - fraction), 2)

    def update_shipping_address(self, order_id: str, address: str) -> Order:
        """Replace the shipping address of an order that has not shipped."""
        order = self.get_order(order_id)
        if order.status not in {OrderStatus.PENDING, OrderStatus.PAID}:
            raise InvalidStatusTransition("shipping address can no longer change")
        cleaned = address.strip()
        if not cleaned:
            raise ValidationError("shipping_address must not be empty")
        order.shipping_address = cleaned
        return order

    def cancel_order(self, order_id: str) -> Order:
        """Cancel a pending or paid order."""
        return self._transition(order_id, OrderStatus.CANCELLED)

    def pay_order(self, order_id: str) -> Order:
        """Mark a pending order as paid."""
        return self._transition(order_id, OrderStatus.PAID)

    def ship_order(self, order_id: str) -> Order:
        """Mark a paid order as shipped."""
        return self._transition(order_id, OrderStatus.SHIPPED)

    def deliver_order(self, order_id: str) -> Order:
        """Mark a shipped order as delivered."""
        return self._transition(order_id, OrderStatus.DELIVERED)

    def summary_rows(self) -> list[dict[str, Any]]:
        """Return display rows used by the demo CLI and reports."""
        rows: list[dict[str, Any]] = []
        for order in self.database.list_orders():
            summary = summarize(order)
            rows.append(
                {
                    "order": summary.order_id[:8],
                    "status": summary.status,
                    "items": summary.item_count,
                    "subtotal": f"{summary.subtotal:.2f}",
                    "shipping": f"{summary.shipping:.2f}",
                    "total": f"{summary.total:.2f}",
                }
            )
        return rows

    def _transition(self, order_id: str, target: OrderStatus) -> Order:
        """Move an order to ``target`` or raise ``InvalidStatusTransition``."""
        order = self.get_order(order_id)
        if target not in ALLOWED_TRANSITIONS[order.status]:
            raise InvalidStatusTransition(
                f"cannot change order {order.entity_id[:8]} from "
                f"{order.status} to {target}"
            )
        order.status = target
        return order
