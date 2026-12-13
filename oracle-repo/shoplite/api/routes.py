"""Minimal request router exercising the ShopLite services."""

from __future__ import annotations

from typing import Any

from shoplite.config import describe_environment
from shoplite.db import InMemoryDatabase
from shoplite.models.order import LineItem
from shoplite.models.user import User
from shoplite.services.orders import (
    OrderError,
    OrderNotFoundError,
    OrderService,
    summarize,
)
from shoplite.utils.logging_utils import log_call
from shoplite.utils.validators import ValidationError, validate_email


class ApiError(ValueError):
    """Error carrying an HTTP-like status code."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


class Router:
    """Dispatch simple method and path pairs to application handlers."""

    def __init__(self, database: InMemoryDatabase | None = None) -> None:
        self.database = database or InMemoryDatabase()
        self.orders = OrderService(self.database)

    @log_call
    def dispatch_request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Route one simulated request and normalize application errors."""
        body = payload or {}
        try:
            if method == "GET" and path == "/health":
                return self.health()
            if method == "POST" and path == "/users":
                return self.create_user(body)
            if method == "GET" and path.startswith("/users/"):
                return self.get_user(path.rsplit("/", 1)[-1])
            if method == "POST" and path == "/orders":
                return self.create_order(body)
            if method == "GET" and path.startswith("/orders/"):
                return self.get_order(path.rsplit("/", 1)[-1])
            if method == "POST" and path.endswith("/cancel") and path.startswith("/orders/"):
                return self.cancel_order(path.split("/")[2])
        except ValidationError as exc:
            raise ApiError(422, str(exc)) from exc
        except OrderNotFoundError as exc:
            raise ApiError(404, str(exc)) from exc
        except OrderError as exc:
            raise ApiError(409, str(exc)) from exc
        except KeyError as exc:
            raise ApiError(404, str(exc)) from exc
        raise ApiError(404, f"no route for {method} {path}")

    def health(self) -> dict[str, Any]:
        """Return configuration facts and the current user count."""
        details = describe_environment()
        details["users"] = self.database.user_count
        return details

    def create_user(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create and store a customer account."""
        email = validate_email(str(payload.get("email", "")))
        full_name = str(payload.get("full_name", "")).strip()
        if not full_name:
            raise ValidationError("full_name must not be empty")
        user = User(email, full_name)
        self.database.add_user(user)
        return {
            "id": user.entity_id,
            "email": user.email,
            "full_name": user.full_name,
        }

    def get_user(self, user_id: str) -> dict[str, Any]:
        """Return one stored customer."""
        return self.database.get_user(user_id).to_dict()

    def create_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Build line items and delegate order creation to the service."""
        user = self.database.get_user(str(payload.get("user_id", "")))
        raw_lines = payload.get("lines", [])
        if not isinstance(raw_lines, list):
            raise ValidationError("lines must be a list")
        lines = [
            LineItem(
                product_id=str(item["product_id"]),
                unit_price=float(item["unit_price"]),
                quantity=int(item["quantity"]),
            )
            for item in raw_lines
            if isinstance(item, dict)
        ]
        order = self.orders.create_order(
            user,
            lines,
            str(payload.get("shipping_address", "")),
        )
        summary = summarize(order)
        return {
            "id": order.entity_id,
            "status": summary.status,
            "total": summary.total,
        }

    def get_order(self, order_id: str) -> dict[str, Any]:
        """Return one order with its computed summary."""
        order = self.orders.get_order(order_id)
        summary = summarize(order)
        return {
            "id": summary.order_id,
            "user_id": summary.user_id,
            "status": summary.status,
            "items": summary.item_count,
            "subtotal": summary.subtotal,
            "shipping": summary.shipping,
            "total": summary.total,
        }

    def cancel_order(self, order_id: str) -> dict[str, Any]:
        """Cancel an order through the service layer."""
        order = self.orders.cancel_order(order_id)
        return {"id": order.entity_id, "status": str(order.status)}
