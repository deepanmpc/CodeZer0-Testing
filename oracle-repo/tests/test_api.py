"""Tests for the demo request router."""

import pytest

from shoplite.api.routes import ApiError, Router
from shoplite.db import InMemoryDatabase


@pytest.fixture
def router() -> Router:
    database = InMemoryDatabase()
    database.seed()
    return Router(database)


def test_health_and_create_user(router: Router) -> None:
    health = router.dispatch_request("GET", "/health")
    assert health["users"] == 3
    created = router.dispatch_request(
        "POST",
        "/users",
        {"email": "new@example.com", "full_name": "New User"},
    )
    assert created["email"] == "new@example.com"
    assert router.dispatch_request("GET", "/health")["users"] == 4


def test_create_user_rejects_invalid_email(router: Router) -> None:
    with pytest.raises(ApiError) as error:
        router.dispatch_request(
            "POST",
            "/users",
            {"email": "bad", "full_name": "Bad"},
        )
    assert error.value.status == 422


def test_create_and_get_order(router: Router) -> None:
    user = router.database.list_users()[0]
    created = router.dispatch_request(
        "POST",
        "/orders",
        {
            "user_id": user.entity_id,
            "shipping_address": "Main Street 1",
            "lines": [{"product_id": "sku-1", "unit_price": 10.0, "quantity": 2}],
        },
    )
    assert created["status"] == "pending"
    fetched = router.dispatch_request("GET", f"/orders/{created['id']}")
    assert fetched["items"] == 2
    assert fetched["total"] == created["total"]


def test_unknown_route_and_unknown_order(router: Router) -> None:
    with pytest.raises(ApiError) as error:
        router.dispatch_request("DELETE", "/orders/1")
    assert error.value.status == 404
    with pytest.raises(ApiError) as missing:
        router.dispatch_request("GET", "/orders/does-not-exist")
    assert missing.value.status == 404


def test_cancel_order_route(router: Router) -> None:
    user = router.database.list_users()[0]
    created = router.dispatch_request(
        "POST",
        "/orders",
        {
            "user_id": user.entity_id,
            "shipping_address": "Main Street 1",
            "lines": [{"product_id": "sku-1", "unit_price": 10.0, "quantity": 1}],
        },
    )
    cancelled = router.dispatch_request("POST", f"/orders/{created['id']}/cancel")
    assert cancelled["status"] == "cancelled"
