"""Tests for the ShopLite models."""

from shoplite.models.order import LineItem, Order, OrderStatus
from shoplite.models.user import AdminUser, User


def test_user_normalizes_email_and_display_name() -> None:
    user = User("  Ana.Lopez@Example.COM ", "Ana Lopez")
    assert user.email == "ana.lopez@example.com"
    assert user.display_name() == "Ana Lopez"
    assert user.is_admin() is False
    assert user.is_active is True


def test_user_falls_back_to_email_local_part() -> None:
    user = User("dev@example.com", "   ")
    assert user.display_name() == "dev"


def test_admin_overrides_is_admin_and_holds_permissions() -> None:
    admin = AdminUser("ops@example.com", "Ops")
    assert admin.is_admin() is True
    assert admin.can("orders:write") is True
    admin.grant("refunds:write")
    assert admin.can("refunds:write") is True


def test_line_item_and_order_serialization() -> None:
    lines = [LineItem("sku-1", 10.0, 2), LineItem("sku-2", 2.5, 4)]
    order = Order("user-1", lines, "Main Street 1")
    assert order.item_count == 6
    assert order.lines[0].subtotal == 20.0
    assert order.status is OrderStatus.PENDING
    serialized = order.to_dict()
    assert serialized["user_id"] == "user-1"
    assert len(serialized["lines"]) == 2
