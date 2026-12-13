"""Tests for order services."""

from datetime import UTC, datetime

import pytest

from shoplite.db import InMemoryDatabase
from shoplite.models.order import LineItem, Order, OrderStatus
from shoplite.models.user import User
from shoplite.services import orders, pricing
from shoplite.utils.validators import ValidationError


@pytest.fixture
def database() -> InMemoryDatabase:
    db = InMemoryDatabase()
    db.seed()
    return db


@pytest.fixture
def user(database: InMemoryDatabase) -> User:
    return database.list_users()[0]


@pytest.fixture
def service(database: InMemoryDatabase) -> orders.OrderService:
    return orders.OrderService(database)


def make_order(user: User, lines: list[LineItem] | None = None) -> Order:
    return Order(
        user_id=user.entity_id,
        lines=lines or [LineItem("sku-1", 20.0, 2)],
        shipping_address="Main Street 1",
    )


def test_calculate_total_includes_config_tax_and_shipping() -> None:
    order = make_order(User("buyer@example.com", "Buyer"))
    assert orders.order_subtotal(order) == 40.0
    assert orders.calculate_shipping(40.0) == 4.95
    assert orders.calculate_total(order) == 48.25


def test_calculate_total_free_shipping_threshold() -> None:
    order = Order("u1", [LineItem("sku-1", 100.0, 1)], "Main Street 1")
    assert orders.calculate_shipping(100.0) == 0.0
    assert orders.calculate_total(order) == 108.25
    assert orders.calculate_total(order, include_shipping=False) == 108.25


def test_orders_and_pricing_calculate_total_differ() -> None:
    lines = [LineItem("sku-1", 20.0, 2)]
    order = Order("u1", lines, "Main Street 1")
    assert orders.calculate_total(order) == 48.25
    assert pricing.calculate_total(lines) == 42.8


def test_create_order_requires_registered_user(service: orders.OrderService) -> None:
    stranger = User("new@example.com", "New")
    with pytest.raises(orders.OrderError):
        service.create_order(stranger, [LineItem("sku-1", 5.0, 1)], "Main Street 1")


def test_create_order_persists_and_summarizes(
    service: orders.OrderService,
    user: User,
) -> None:
    order = service.create_order(
        user,
        [LineItem("sku-1", 10.0, 2), LineItem("sku-2", 5.0, 3)],
        " Main Street 9 ",
    )
    assert order.status is OrderStatus.PENDING
    assert order.shipping_address == "Main Street 9"
    summary = service.summarize_order(order.entity_id)
    assert summary.item_count == 5
    assert summary.total == orders.calculate_total(order)


def test_create_order_merges_duplicate_lines(
    service: orders.OrderService,
    user: User,
) -> None:
    order = service.create_order(
        user,
        [LineItem("sku-1", 10.0, 1), LineItem("sku-1", 10.0, 2)],
        "Main Street 1",
    )
    assert len(order.lines) == 1
    assert order.lines[0].quantity == 3


def test_merge_duplicate_lines_rejects_conflicting_prices() -> None:
    with pytest.raises(ValidationError):
        orders.merge_duplicate_lines(
            [LineItem("sku-1", 10.0, 1), LineItem("sku-1", 11.0, 1)]
        )


def test_make_line_validator_limits_quantity() -> None:
    validator = orders.make_line_validator(max_quantity=2)
    validator(LineItem("sku-1", 5.0, 2))
    with pytest.raises(ValidationError):
        validator(LineItem("sku-2", 5.0, 3))


def test_status_lifecycle_and_cancel_rules(
    service: orders.OrderService,
    user: User,
) -> None:
    order = service.create_order(user, [LineItem("sku-1", 10.0, 1)], "Main Street 1")
    assert service.pay_order(order.entity_id).status is OrderStatus.PAID
    assert service.ship_order(order.entity_id).status is OrderStatus.SHIPPED
    with pytest.raises(orders.InvalidStatusTransition):
        service.cancel_order(order.entity_id)
    assert service.deliver_order(order.entity_id).status is OrderStatus.DELIVERED


def test_cancel_pending_order(service: orders.OrderService, user: User) -> None:
    order = service.create_order(user, [LineItem("sku-1", 10.0, 1)], "Main Street 1")
    assert service.cancel_order(order.entity_id).status is OrderStatus.CANCELLED


def test_discount_and_confirmation(
    service: orders.OrderService,
    user: User,
) -> None:
    order = service.create_order(user, [LineItem("sku-1", 100.0, 1)], "Main Street 1")
    assert service.apply_discount(order.entity_id, "SAVE10") == pytest.approx(97.42)
    notification = service.confirmation_for(order)
    assert notification.recipient == user.email
    assert "order" in notification.subject
    reference = service.send_confirmation(order.entity_id)
    assert reference.startswith("simulated:email:")


def test_estimate_delivery_skips_weekend() -> None:
    friday = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
    monday = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
    assert orders.estimate_delivery(friday, business_days=1) == monday


def test_summary_groups_and_largest_order(
    service: orders.OrderService,
    user: User,
) -> None:
    first = service.create_order(user, [LineItem("sku-1", 10.0, 1)], "A Street 1")
    second = service.create_order(user, [LineItem("sku-2", 20.0, 1)], "A Street 2")
    service.pay_order(second.entity_id)
    rows = service.summary_rows()
    assert len(rows) == 2
    assert service.count_statuses() == {"pending": 1, "paid": 1}
    assert service.largest_order() is not None
    grouped = service.group_orders()
    assert set(grouped) == {"pending", "paid"}
    user_orders = service.list_orders_for_user(user.entity_id)
    assert {order.entity_id for order in user_orders} == {
        first.entity_id,
        second.entity_id,
    }
