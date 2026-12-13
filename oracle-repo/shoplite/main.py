"""Demo entry point for the ShopLite fixture application."""

from __future__ import annotations

from tabulate import tabulate

from shoplite.db import InMemoryDatabase
from shoplite.models.order import LineItem
from shoplite.services.orders import OrderService
from shoplite.utils.logging_utils import configure_logging


def build_demo_database() -> InMemoryDatabase:
    """Create an in-memory database with demo users and one order."""
    database = InMemoryDatabase()
    database.seed()
    first_user = database.list_users()[0]
    service = OrderService(database)
    service.create_order(
        first_user,
        [
            LineItem(product_id="sku-100", unit_price=19.99, quantity=2),
            LineItem(product_id="sku-200", unit_price=5.50, quantity=1),
        ],
        "Demo Street 1, 10115 Berlin",
    )
    return database


def order_rows(database: InMemoryDatabase) -> list[dict[str, object]]:
    """Return the rows used by the demo order table."""
    return OrderService(database).summary_rows()


def main() -> int:
    """Print the demo order table and exit successfully."""
    configure_logging()
    database = build_demo_database()
    print(tabulate(order_rows(database), headers="keys", tablefmt="simple"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
