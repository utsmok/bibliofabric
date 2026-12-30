"""Sync twins of ``bibliofabric._async._concurrency``.

Hand-written and excluded from generation, like its async counterpart. This
module never touches an event loop: plain ``time.sleep``, ``threading``
locks, and a thread pool for bounded batch calls.
"""

import inspect
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from typing import Any, Literal

from ..exceptions import ConfigurationError, QuotaExhaustedError

sleep = time.sleep
"""Pacing sleep."""

Lock = threading.Lock
"""Mutex."""


def _now() -> float:
    """Monotonic clock used for pacing."""
    return time.monotonic()


class Limiter:
    """Per-class minimum-interval gates, window caps, and quota holds under one shared concurrency bound.

    Thread-safe twin of the async limiter with the same behavior: one
    minimum-interval gate per class, booked in O(1) on a shared monotonic
    timeline; one fixed window of ``(max_requests, window_seconds)`` per
    declared class whose first request inside it starts the window; and one
    exhausted-quota hold per class that :meth:`update_quota` latches from
    upstream quota headers. Undeclared rate classes fall back to
    ``"default"``. One shared concurrency bound is claimed after waiting, so
    waiting callers of one class never starve another class's concurrency
    slots. State is in-process only.
    """

    def __init__(
        self,
        rate_limits: Mapping[str, float | None],
        max_concurrency: int,
        window_limits: Mapping[str, tuple[int, float]] | None = None,
        *,
        quota_policy: Literal["wait", "raise"] = "wait",
        max_quota_wait: float = 3600.0,
    ) -> None:
        if max_concurrency <= 0:
            raise ValueError(
                f"max_concurrency must be positive, got {max_concurrency}."
            )
        self._intervals: dict[str, float | None] = {
            name: (1.0 / rate if rate is not None and rate > 0 else None)
            for name, rate in rate_limits.items()
        }
        self._windows: dict[str, tuple[int, float]] = dict(window_limits or {})
        for name, window in self._windows.items():
            cap, span = window
            if cap < 1:
                raise ValueError(
                    f"window_limits[{name!r}] cap must be at least 1, got {cap}."
                )
            if not span > 0:
                raise ValueError(
                    f"window_limits[{name!r}] window must be positive, got {span}."
                )
        if quota_policy not in ("wait", "raise"):
            raise ValueError(
                f"quota_policy must be 'wait' or 'raise', got {quota_policy!r}."
            )
        if max_quota_wait < 0:
            raise ValueError(
                f"max_quota_wait must be non-negative, got {max_quota_wait}."
            )
        self._quota_policy = quota_policy
        self._max_quota_wait = max_quota_wait
        self._slots = threading.Semaphore(max_concurrency)
        self._gates: dict[str, threading.Lock] = {
            name: threading.Lock()
            for name, interval in self._intervals.items()
            if interval is not None
        }
        self._next_slot: dict[str, float] = {}
        self._window_gate = threading.Lock()
        self._window_count: dict[str, int] = {}
        self._window_start: dict[str, float] = {}
        self._quota_gate = threading.Lock()
        self._quota_ready: dict[str, float | None] = {}
        self._cooldown_gate = threading.Lock()
        self._cooldown: dict[str, float] = {}

    def _effective(self, _rate_class: str) -> str:
        """Return the declared class backing ``_rate_class``; undeclared names fall back to ``"default"``."""
        if _rate_class in self._intervals or _rate_class in self._windows:
            return _rate_class
        return "default"

    def update_quota(
        self,
        _rate_class: str,
        *,
        remaining: float,
        reset_in: float | None,
    ) -> None:
        """Latch or clear the exhausted-quota hold observed on a response.

        ``remaining`` is what the upstream still allows; at or below zero the
        class stops sending until ``reset_in`` seconds from now. ``reset_in``
        of ``None`` means the response reported no usable reset time, which
        makes the next :meth:`acquire` of the class raise
        :class:`QuotaExhaustedError <..exceptions.QuotaExhaustedError>`. A
        positive ``remaining`` clears the hold.
        """
        effective = self._effective(_rate_class)
        with self._quota_gate:
            if remaining > 0:
                self._quota_ready.pop(effective, None)
            elif reset_in is None:
                self._quota_ready[effective] = None
            else:
                self._quota_ready[effective] = _now() + max(0.0, reset_in)

    def _quota_delay(self, effective: str) -> float:
        """Seconds to wait out the class's quota hold; ``0.0`` when clear.

        Caller holds ``self._quota_gate``. Raises
        :class:`QuotaExhaustedError` under the ``"raise"`` policy, when the
        reset time is unknown, or when the wait exceeds ``max_quota_wait``.
        """
        if effective not in self._quota_ready:
            return 0.0
        ready = self._quota_ready[effective]
        if ready is None:
            raise QuotaExhaustedError(
                f"Rate class {effective!r} quota is exhausted and the response "
                "reported no usable reset time."
            )
        wait = ready - _now()
        if wait <= 0:
            del self._quota_ready[effective]
            return 0.0
        if self._quota_policy == "raise":
            raise QuotaExhaustedError(
                f"Rate class {effective!r} quota is exhausted (reset in "
                f"{wait:.0f}s) and quota_exceeded is 'raise'."
            )
        if wait > self._max_quota_wait:
            raise QuotaExhaustedError(
                f"Rate class {effective!r} quota resets in {wait:.0f}s, above "
                f"the max_quota_wait of {self._max_quota_wait:g}s."
            )
        return wait

    def _window_delay(self, effective: str) -> float:
        """Seconds until the class's window admits one more request; counts the admission.

        Caller holds ``self._window_gate``. ``0.0`` means admitted: the
        counter is already incremented.
        """
        window = self._windows.get(effective)
        if window is None:
            return 0.0
        cap, span = window
        now = _now()
        start = self._window_start.get(effective)
        if start is None or now - start >= span:
            self._window_start[effective] = now
            self._window_count[effective] = 1
            return 0.0
        if self._window_count[effective] < cap:
            self._window_count[effective] += 1
            return 0.0
        return start + span - now

    def defer(self, rate_class: str, seconds: float) -> None:
        """Hold the class back for ``seconds`` (a Retry-After cooldown).

        Shared across every concurrent caller of the class: after one call
        reads a Retry-After, the others wait out the same deadline instead
        of hitting the upstream too. The deadline is wall-clock relative to
        now; a later call keeps the farthest deadline.
        """
        effective = self._effective(rate_class)
        if seconds <= 0:
            return
        deadline = _now() + seconds
        with self._cooldown_gate:
            current = self._cooldown.get(effective)
            if current is None or deadline > current:
                self._cooldown[effective] = deadline

    def _cooldown_wait(self, effective: str) -> float:
        """Seconds left in the class's cooldown; clears it once passed."""
        with self._cooldown_gate:
            deadline = self._cooldown.get(effective)
            if deadline is None:
                return 0.0
            wait = deadline - _now()
            if wait <= 0:
                del self._cooldown[effective]
                return 0.0
        return wait

    def acquire(self, rate_class: str = "default") -> None:
        """Wait out quota, cooldown, and window holds and the class's next pacing slot, then claim a concurrency slot."""
        effective = self._effective(rate_class)
        while True:
            wait = self._cooldown_wait(effective)
            if wait <= 0:
                break
            sleep(wait)
        while True:
            with self._quota_gate:
                delay = self._quota_delay(effective)
            if delay <= 0:
                break
            sleep(delay)
        while True:
            with self._window_gate:
                delay = self._window_delay(effective)
            if delay <= 0:
                break
            sleep(delay)

        if rate_class in self._intervals:
            effective_class = rate_class
            interval = self._intervals[rate_class]
        else:
            effective_class = "default"
            interval = self._intervals.get("default")

        if interval is not None:
            gate = self._gates[effective_class]
            with gate:
                now = _now()
                slot = max(now, self._next_slot.get(effective_class, float("-inf")))
                self._next_slot[effective_class] = slot + interval
            wait = slot - now
            if wait > 0:
                sleep(wait)

        self._slots.acquire()

    def release(self) -> None:
        """Give back the concurrency slot taken by :meth:`acquire`."""
        self._slots.release()


class OriginGate:
    """Minimum interval shared by every ``shared_pacing`` client on one origin.

    Thread-safe twin of the async gate. It paces and nothing else. It holds
    no slots, windows, or quota state, which stay with each client's own
    :class:`Limiter`. It keeps the slowest interval registered so far and
    one next-slot timestamp; :meth:`wait` reserves the next slot on that
    timeline and sleeps outside the lock, like the pacing step of
    :meth:`Limiter.acquire`.
    """

    def __init__(self, interval: float) -> None:
        self._interval = interval
        self._lock: threading.Lock = threading.Lock()
        self._next_slot = float("-inf")

    def tighten(self, interval: float) -> None:
        """Slow the gate down to ``interval``; a faster interval changes nothing."""
        with self._lock:
            self._interval = max(self._interval, interval)

    def wait(self) -> None:
        """Reserve the next slot on the shared timeline and sleep until it starts."""
        with self._lock:
            now = _now()
            slot = max(now, self._next_slot)
            self._next_slot = slot + self._interval
        wait = slot - now
        if wait > 0:
            sleep(wait)


def maybe_await(value: Any) -> Any:
    """Return ``value`` unchanged; raise ``TypeError`` if given an awaitable."""
    if inspect.isawaitable(value):
        if inspect.iscoroutine(value):
            value.close()
        raise TypeError(
            "Sync clients cannot await an async callback; pass a synchronous function."
        )
    return value


def run_in_thread[R](fn: Callable[..., R], /, *args: Any, **kwargs: Any) -> R:
    """Call ``fn(*args, **kwargs)`` directly; the async twin uses a thread."""
    return fn(*args, **kwargs)


def run_bounded[T, R](
    fn: Callable[[T], R],
    items: Sequence[T],
    concurrency: int,
) -> list[R]:
    """Run ``fn`` over ``items`` on at most ``concurrency`` threads.

    Results keep the input order; the first failure cancels queued futures and
    re-raises. Each call runs in a copy of the caller's context, so
    ``disable_retries()`` also holds in the worker threads.
    """
    if concurrency <= 0:
        raise ValueError(f"concurrency must be positive, got {concurrency}.")
    if not items:
        return []
    executor = ThreadPoolExecutor(max_workers=min(concurrency, len(items)))
    futures = [executor.submit(copy_context().run, fn, item) for item in items]
    failed = False
    try:
        return [future.result() for future in futures]
    except BaseException:
        failed = True
        raise
    finally:
        executor.shutdown(wait=True, cancel_futures=failed)


def run_chunks[T, R](
    fn: Callable[[T], R],
    chunks: Sequence[T],
    *,
    concurrency: int | None = None,
    default_concurrency: int,
) -> list[R]:
    """Run ``fn`` over ``chunks`` with bounded concurrency, in input order.

    ``concurrency`` of ``None`` means ``default_concurrency``; a
    non-positive ``concurrency`` raises :class:`ConfigurationError`. A single
    chunk or a bound of 1 runs as a plain loop, so no later chunk starts or
    reserves a pacing slot after a failure. Larger bounds go through
    :func:`run_bounded`.
    """
    if concurrency is not None and concurrency <= 0:
        raise ConfigurationError(f"concurrency must be positive, got {concurrency}.")
    bound = default_concurrency if concurrency is None else concurrency
    if bound == 1 or len(chunks) <= 1:
        return [fn(chunk) for chunk in chunks]
    return run_bounded(fn, chunks, bound)
