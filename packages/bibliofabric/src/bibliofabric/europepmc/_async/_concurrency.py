"""Callback helpers for the async client.

This module is skipped by ``scripts/unasync.py`` (which ignores files named
``_concurrency.py``); the sync variant gets the hand-written twin at
``bibliofabric.europepmc/_sync/_concurrency.py``.
"""

import inspect
from typing import Any


async def maybe_await(value: Any) -> Any:
    """Await ``value`` when it is awaitable, else return it unchanged."""
    if inspect.isawaitable(value):
        return await value
    return value


__all__ = ["maybe_await"]
