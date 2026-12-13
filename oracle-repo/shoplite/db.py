"""In-memory persistence layer with demo seed data."""

from __future__ import annotations

from dateutil.parser import isoparse

from shoplite.models.order import Order
from shoplite.models.user import User

DEMO_USERS: tuple[dict[str, str], ...] = (
    {
        "email": "ana.lopez@example.com",
        "full_name": "Ana López",
        "created_at": "2025-01-04T09:15:00+01:00",
    },
    {
        "email": "li.lei@example.com",
        "full_name": "李雷",
        "created_at": "2025-02-11T14:40:00+08:00",
    },
    {
        "email": "max.schroeder@example.com",
        "full_name": "Max Schröder",
        "created_at": "2025-03-02T07:05:00+01:00",
    },
)


class InMemoryDatabase:
    """Process-local store used instead of a real database."""

    def __init__(self) -> None:
        self._users: dict[str, User] = {}
        self._orders: dict[str, Order] = {}
        self._user_ids_by_email: dict[str, str] = {}

    @property
    def user_count(self) -> int:
        """Return the number of stored users."""
        return len(self._users)

    def seed(self) -> None:
        """Load demo users, parsing their timestamps with python-dateutil."""
        for record in DEMO_USERS:
            user = User(record["email"], record["full_name"])
            user.created_at = isoparse(record["created_at"])
            self.add_user(user)

    def add_user(self, user: User) -> User:
        """Store a user and index the normalized email address."""
        self._users[user.entity_id] = user
        self._user_ids_by_email[user.email] = user.entity_id
        return user

    def get_user(self, user_id: str) -> User:
        """Return a user by id, raising ``KeyError`` when absent."""
        try:
            return self._users[user_id]
        except KeyError as exc:
            raise KeyError(f"unknown user id: {user_id}") from exc

    def find_user_by_email(self, email: str) -> User | None:
        """Return a user by normalized email, or ``None``."""
        user_id = self._user_ids_by_email.get(email.strip().lower())
        return self._users.get(user_id) if user_id else None

    def list_users(self) -> list[User]:
        """Return all users ordered by email address."""
        return sorted(self._users.values(), key=lambda user: user.email)

    def add_order(self, order: Order) -> Order:
        """Store an order and return it."""
        self._orders[order.entity_id] = order
        return order

    def get_order(self, order_id: str) -> Order:
        """Return an order by id, raising ``KeyError`` when absent."""
        try:
            return self._orders[order_id]
        except KeyError as exc:
            raise KeyError(f"unknown order id: {order_id}") from exc

    def list_orders(self) -> list[Order]:
        """Return all orders ordered by creation time."""
        return sorted(self._orders.values(), key=lambda order: order.created_at)

    def orders_for_user(self, user_id: str) -> list[Order]:
        """Return the orders that belong to one user."""
        return [order for order in self.list_orders() if order.user_id == user_id]

    def reset(self) -> None:
        """Clear all stored users and orders."""
        self._users.clear()
        self._orders.clear()
        self._user_ids_by_email.clear()
