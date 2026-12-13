"""Logging configuration and the ``@log_call`` decorator."""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger("shoplite")


def configure_logging(level: str = "INFO") -> None:
    """Configure the package logger once for console output."""
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        logger.addHandler(handler)
    logger.setLevel(level.upper())


def describe_call(args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
    """Render arguments for a debug log line without assuming types."""
    rendered = [repr(arg) for arg in args]
    rendered.extend(f"{name}={value!r}" for name, value in sorted(kwargs.items()))
    return ", ".join(rendered)


def log_call(func: Callable[P, R]) -> Callable[P, R]:
    """Wrap ``func`` with debug logging while preserving its metadata."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        logger.debug("calling %s(%s)", func.__name__, describe_call(args, kwargs))
        result = func(*args, **kwargs)
        logger.debug("%s returned %r", func.__name__, result)
        return result

    return wrapper
