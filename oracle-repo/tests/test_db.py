"""Tests for the demo in-memory database."""

from shoplite.db import DEMO_USERS, InMemoryDatabase


def test_seed_parses_timestamps_and_normalizes_emails() -> None:
    database = InMemoryDatabase()
    database.seed()
    assert database.user_count == len(DEMO_USERS)
    users = database.list_users()
    assert users[0].email == "ana.lopez@example.com"
    assert users[0].created_at.year == 2025


def test_find_user_is_case_insensitive() -> None:
    database = InMemoryDatabase()
    database.seed()
    user = database.find_user_by_email("LI.LEI@EXAMPLE.COM")
    assert user is not None
    assert user.full_name == DEMO_USERS[1]["full_name"]
    assert database.find_user_by_email("missing@example.com") is None


def test_reset_clears_store() -> None:
    database = InMemoryDatabase()
    database.seed()
    database.reset()
    assert database.user_count == 0
    assert database.list_orders() == []
