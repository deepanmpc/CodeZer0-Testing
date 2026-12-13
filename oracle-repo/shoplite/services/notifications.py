"""Outbound notification formatting for the demo store."""

from __future__ import annotations

from dataclasses import dataclass

from rich.console import Console

from shoplite.config import APP_NAME, DEFAULT_CURRENCY

console = Console(highlight=False)


@dataclass(frozen=True, slots=True)
class Notification:
    """One simulated outbound message."""

    channel: str
    recipient: str
    subject: str
    body: str


def build_order_confirmation(email: str, order_id: str, total: float) -> Notification:
    """Create the confirmation payload for a new order."""
    subject = f"{APP_NAME} order {order_id[:8]} confirmed"
    body = f"Thank you! Your order total is {total:.2f} {DEFAULT_CURRENCY}."
    return Notification(channel="email", recipient=email, subject=subject, body=body)


def build_shipping_update(email: str, order_id: str, status: str) -> Notification:
    """Create a shipping status update for a customer."""
    subject = f"{APP_NAME} order {order_id[:8]} is {status}"
    body = f"Your order is now {status}. We will keep you posted."
    return Notification(channel="email", recipient=email, subject=subject, body=body)


def send(notification: Notification) -> str:
    """Simulate dispatch and return a delivery reference."""
    console.print(f"{APP_NAME} -> {notification.recipient}: {notification.subject}")
    return f"simulated:{notification.channel}:{notification.recipient}"
