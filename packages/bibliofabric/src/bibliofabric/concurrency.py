"""Concurrency primitives for client authors.

The async variants of :class:`Limiter`, :func:`maybe_await`,
:func:`run_bounded`, :func:`run_chunks`, and :func:`run_in_thread` live
here; the generated sync twins import the thread-based implementations from
``bibliofabric._sync.concurrency`` (a ``scripts/unasync.py`` rewrite of
``bibliofabric/_async/concurrency.py``).
"""

from ._async.concurrency import (
    Limiter,
    maybe_await,
    run_bounded,
    run_chunks,
    run_in_thread,
)

__all__ = ["Limiter", "maybe_await", "run_bounded", "run_chunks", "run_in_thread"]
