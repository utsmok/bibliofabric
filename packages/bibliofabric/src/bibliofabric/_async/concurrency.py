"""Concurrency primitives for client authors (async variants).

Import :class:`Limiter`, :func:`maybe_await`, :func:`run_bounded`, and
:func:`run_chunks` from ``bibliofabric.concurrency`` in your own async code.
``scripts/unasync.py`` maps that import to ``bibliofabric._sync.concurrency``
in generated sync twins, which binds the thread-based implementations.
"""

from ._concurrency import Limiter, maybe_await, run_bounded, run_chunks

__all__ = ["Limiter", "maybe_await", "run_bounded", "run_chunks"]
