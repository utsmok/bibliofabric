"""Concurrency primitives for client authors (async variants).

Import :class:`Limiter`, :func:`maybe_await`, and :func:`run_bounded` from
``bibliofabric.concurrency`` in your own async code. ``scripts/unasync.py``
maps that import to ``bibliofabric._sync.concurrency`` in generated sync
twins, which binds the thread-based implementations.
"""

from ._concurrency import Limiter, maybe_await, run_bounded

__all__ = ["Limiter", "maybe_await", "run_bounded"]
