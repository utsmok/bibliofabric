"""Async I/O primitives for the ``_async`` modules.

``scripts/unasync.py`` turns ``_async`` modules into their sync twins
(``bibliofabric._sync``); the sync twin of this module is hand-written and
excluded from generation. I/O code imports everything async-specific from
here and never from ``asyncio`` directly, so token replacement is all the
generator has to do.
"""

import asyncio
import inspect
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any, Literal

from ..exceptions import ConfigurationError, QuotaExhaustedError

sleep = asyncio.sleep
"""Pacing sleep; the sync twin replaces it with ``time.sleep``."""

Lock = asyncio.Lock
"""Mutex; the sync twin replaces it with ``threading.Lock``."""


def _now() -> float:
    """Monotonic clock used for pacing."""
    return time.monotonic()


class Limiter:
    """Per-class minimum-interval gates, window caps, and quota holds under one shared concurrency bound.

    ``rate_limits`` maps a class name to its allowed requests per second;
    ``None`` or a non-positive rate disables spacing for that class.
    ``window_limits`` maps a class name to a ``(max_requests, window_seconds)``
    cap: once the class admitted that many requests inside one fixed window,
    further callers wait until the window rolls over (the first request in a
    window starts it). Undeclared rate classes fall back to ``"default"`` for
    pacing, windows, and quota holds alike. :meth:`acquire` first waits out an
    exhausted-quota hold (:meth:`update_quota` latches one), then the class's
    window, then reserves the class's next slot on a shared monotonic
    timeline, sleeping outside the locks before taking a concurrency slot (so
    waiting callers of one class never starve another class's concurrency
    slots), and then claims a concurrency slot.

    State is in-process only; nothing persists across client instances.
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
        self._slots = asyncio.Semaphore(max_concurrency)
        self._gates: dict[str, asyncio.Lock] = {
            name: asyncio.Lock()
            for name, interval in self._intervals.items()
            if interval is not None
        }
        self._next_slot: dict[str, float] = {}
        self._window_count: dict[str, int] = {}
        self._window_start: dict[str, float] = {}
        self._quota_ready: dict[str, float | None] = {}
        self._cooldown: dict[str, float] = {}
        self._loop: asyncio.AbstractEventLoop | None = None

    def _effective(self, _rate_class: str) -> str:
        """Return the declared class backing ``_rate_class``.

        A name declared through ``rate_limits`` or ``window_limits`` is used
        as is; anything else falls back to ``"default"``, mirroring pacing.
        """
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
        if remaining > 0:
            self._quota_ready.pop(effective, None)
        elif reset_in is None:
            self._quota_ready[effective] = None
        else:
            self._quota_ready[effective] = _now() + max(0.0, reset_in)

    def _quota_delay(self, effective: str) -> float:
        """Seconds to wait out the class's quota hold; ``0.0`` when clear.

        Raises :class:`QuotaExhaustedError` under the ``"raise"`` policy,
        when the reset time is unknown, or when the wait exceeds
        ``max_quota_wait``. Event-loop atomic: no ``await`` inside.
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

        ``0.0`` means admitted: the counter is already incremented. Event-loop
        atomic: no ``await`` inside.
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

    def defer(self, _rate_class: str, seconds: float) -> None:
        """Hold the class back for ``seconds`` (a Retry-After cooldown).

        Shared across every concurrent caller of the class: after one task
        reads a Retry-After, the others wait out the same deadline instead
        of hitting the upstream too. The deadline is wall-clock relative to
        now; a later call keeps the farthest deadline.
        """
        effective = self._effective(_rate_class)
        if seconds <= 0:
            return
        deadline = _now() + seconds
        current = self._cooldown.get(effective)
        if current is None or deadline > current:
            self._cooldown[effective] = deadline

    def _cooldown_wait(self, effective: str) -> float:
        """Seconds left in the class's cooldown; clears it once passed."""
        deadline = self._cooldown.get(effective)
        if deadline is None:
            return 0.0
        wait = deadline - _now()
        if wait <= 0:
            del self._cooldown[effective]
            return 0.0
        return wait

    async def acquire(self, _rate_class: str = "default") -> None:
        """Wait out quota, cooldown, and window holds and the class's next pacing slot, then claim a concurrency slot."""
        effective = self._effective(_rate_class)
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        elif self._loop is not loop:
            raise ConfigurationError(
                "This Limiter is shared by clients on more than one event "
                "loop; its asyncio primitives cannot serve two loops. "
                "Construct and use every client that shares pacing on one "
                "loop."
            )
        while True:
            wait = self._cooldown_wait(effective)
            if wait <= 0:
                break
            await sleep(wait)
        while True:
            delay = self._quota_delay(effective)
            if delay <= 0:
                break
            await sleep(delay)
        while True:
            delay = self._window_delay(effective)
            if delay <= 0:
                break
            await sleep(delay)

        if _rate_class in self._intervals:
            effective_class = _rate_class
            interval = self._intervals[_rate_class]
        else:
            effective_class = "default"
            interval = self._intervals.get("default")

        if interval is not None:
            gate = self._gates[effective_class]
            async with gate:
                now = _now()
                slot = max(now, self._next_slot.get(effective_class, float("-inf")))
                self._next_slot[effective_class] = slot + interval
            wait = slot - now
            if wait > 0:
                await sleep(wait)

        await self._slots.acquire()

    def release(self) -> None:
        """Give back the concurrency slot taken by :meth:`acquire`."""
        self._slots.release()


class OriginGate:
    """Minimum interval shared by every ``shared_pacing`` client on one origin.

    The gate paces and nothing else. It holds no slots, windows, or quota
    state, which stay with each client's own :class:`Limiter`. It keeps the
    slowest interval registered so far and one next-slot timestamp.
    :meth:`wait` reserves the next slot on that timeline and sleeps outside
    the lock, like the pacing step of :meth:`Limiter.acquire`. Like
    :class:`Limiter`, a gate used from two event loops raises
    :class:`ConfigurationError <..exceptions.ConfigurationError>`.
    """

    def __init__(self, interval: float) -> None:
        self._interval = interval
        self._lock: asyncio.Lock = asyncio.Lock()
        self._next_slot = float("-inf")
        self._loop: asyncio.AbstractEventLoop | None = None

    def tighten(self, interval: float) -> None:
        """Slow the gate down to ``interval``; a faster interval changes nothing."""
        self._interval = max(self._interval, interval)

    async def wait(self) -> None:
        """Reserve the next slot on the shared timeline and sleep until it starts."""
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        elif self._loop is not loop:
            raise ConfigurationError(
                "This origin gate is shared by clients on more than one event "
                "loop; its asyncio primitives cannot serve two loops. "
                "Construct and use every client that shares pacing on one loop."
            )
        async with self._lock:
            now = _now()
            slot = max(now, self._next_slot)
            self._next_slot = slot + self._interval
        wait = slot - now
        if wait > 0:
            await sleep(wait)


async def maybe_await(value: Any) -> Any:
    """Await ``value`` when it is awaitable, else return it unchanged."""
    if inspect.isawaitable(value):
        return await value
    return value


async def run_in_thread[R](fn: Callable[..., R], /, *args: Any, **kwargs: Any) -> R:
    """Run ``fn(*args, **kwargs)`` in a worker thread and await its result.

    The sync twin calls ``fn`` directly, so blocking file writes in shared
    I/O code stay off the event loop without a second implementation.
    """
    return await asyncio.to_thread(fn, *args, **kwargs)


async def run_bounded[T, R](
    fn: Callable[[T], Awaitable[R]],
    items: Sequence[T],
    concurrency: int,
) -> list[R]:
    """Run ``fn`` over ``items`` with at most ``concurrency`` tasks in flight.

    Results keep the input order; the first failure cancels remaining sibling
    tasks and re-raises.
    """
    if concurrency <= 0:
        raise ValueError(f"concurrency must be positive, got {concurrency}.")
    if not items:
        return []
    semaphore = asyncio.Semaphore(concurrency)

    async def run(item: T) -> R:
        async with semaphore:
            return await fn(item)

    tasks = [asyncio.create_task(run(item)) for item in items]
    try:
        return list(await asyncio.gather(*tasks))
    except BaseException:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


async def run_chunks[T, R](
    fn: Callable[[T], Awaitable[R]],
    chunks: Sequence[T],
    *,
    concurrency: int | None = None,
    default_concurrency: int,
) -> list[R]:
    """Run ``fn`` over ``chunks`` with bounded concurrency.

    Validates optional ``concurrency`` (raising :class:`ConfigurationError`
    on non-positive values), falls back to ``default_concurrency`` when
    ``concurrency`` is ``None``, and dispatches ``chunks`` via
    :func:`run_bounded`, preserving input order and cancelling remaining
    sibling tasks on the first failure.
    """
    if concurrency is not None and concurrency <= 0:
        raise ConfigurationError(f"concurrency must be positive, got {concurrency}.")
    bound = default_concurrency if concurrency is None else concurrency
    if bound <= 0:
        raise ConfigurationError(
            f"default_concurrency must be positive, got {default_concurrency}."
        )
    return await run_bounded(fn, chunks, bound)
