# Hand-written sync twin; the generator skips files named _concurrency.py.
"""Callback helpers for the sync client."""

import inspect
from typing import Any


def maybe_await(value: Any) -> Any:
    """Return ``value`` unchanged; raise ``TypeError`` if given an awaitable."""
    if inspect.isawaitable(value):
        if inspect.iscoroutine(value):
            value.close()
        raise TypeError(
            "Sync clients cannot await an async callback; pass a synchronous function."
        )
    return value


__all__ = ["maybe_await"]
