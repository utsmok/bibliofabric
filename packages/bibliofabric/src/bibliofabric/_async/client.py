"""Generic API client for bibliofabric-family libraries.

``BaseApiClient`` owns the HTTP lifecycle: default headers, redirects,
retries honoring ``Retry-After``, per-request-class pacing, auth strategy
application, status-to-exception mapping, streaming responses, and credential
redaction in debug logs. It never parses models.
"""

import hashlib
import logging
import math
import time
from collections.abc import (
    AsyncGenerator,
    AsyncIterator,
    Callable,
    Collection,
    Iterable,
    Mapping,
)
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from http import HTTPStatus
from pathlib import Path
from typing import Any, BinaryIO, ClassVar, Self
from uuid import uuid4
from weakref import WeakValueDictionary

import httpx
import tenacity
from pydantic import BaseModel
from tenacity import (
    AsyncRetrying,
    stop_after_attempt,
    stop_after_delay,
    stop_any,
    wait_random_exponential,
)

from .. import cache as cache_module
from ..auth import AuthStrategy, NoAuth
from ..cache import (
    CacheEntry,
    MemoryCache,
    ResponseCache,
    SqliteCache,
    cache_key,
    compute_expires_at,
    extract_vary,
    is_no_store,
    vary_matches,
)
from ..config import BaseApiSettings, retries_enabled
from ..decode import looks_like_challenge
from ..exceptions import (
    APIError,
    AuthError,
    BibliofabricError,
    BlockedError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    TimeoutError,
    attached_request,
    validate_model,
)
from ..unwrap import NullUnwrapper, ResponseUnwrapper
from ..utils import sanitize_headers, sanitize_url
from ._concurrency import Limiter, OriginGate, run_in_thread

logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "PUT", "DELETE"})

#: Method names of :class:`BaseApiClient` plumbing: HTTP lifecycle, retries,
#: streaming, downloads, and response listeners. Introspection tools that
#: expose a client's methods (for example the dashboard's Explore catalog)
#: treat these names as internal everywhere, including on subclasses that
#: override them; every other public method is a resource or helper method.
PLUMBING_METHODS: frozenset[str] = frozenset(
    {
        "request",
        "get_json",
        "stream",
        "download",
        "aclose",
        "add_response_listener",
        "remove_response_listener",
        "add_cache_hit_listener",
        "remove_cache_hit_listener",
        "__aenter__",
        "__aexit__",
    }
)


class _ListenerFailure(BaseException):
    """Internal wrapper around an exception a response listener raised.

    ``BaseException`` keeps the listener crash out of the ``httpx`` request
    mapping and the retry policy: a broken listener must surface as itself,
    never as a network error that retries the upstream request.
    """

    def __init__(self, exc: BaseException) -> None:
        super().__init__(exc)
        self.exc = exc


#: Headers that describe the bytes on the wire, not the decoded body a cache stores.
_WIRE_HEADERS = frozenset({"content-encoding", "content-length", "transfer-encoding"})


def _without_wire_headers(
    headers: Iterable[tuple[str, str]],
) -> tuple[tuple[str, str], ...]:
    """Drop the wire-encoding headers from a stored or replayed response."""
    return tuple(
        (name, value) for name, value in headers if name.lower() not in _WIRE_HEADERS
    )


#: Default ports omitted by normalized origins.
_DEFAULT_PORTS: dict[str, int] = {"http": 80, "https": 443}


def _origin(url: httpx.URL) -> tuple[str, str, int | None]:
    """Return the normalized scheme, host, and port that make an origin."""
    scheme = url.scheme.lower()
    port = url.port
    if port is not None and port == _DEFAULT_PORTS.get(scheme):
        port = None
    return (scheme, url.host.lower(), port)


def _same_origin(url: httpx.URL, other: httpx.URL) -> bool:
    """Whether both URLs share scheme, host, and port."""
    return _origin(url) == _origin(other)


def _redirect_method(method: str, status_code: int) -> str:
    """The method for a redirect hop; browsers rewrite 301/302/303 to ``GET``.

    Mirrors httpx: ``303`` always becomes ``GET`` (except ``HEAD``), ``302``
    becomes ``GET`` (except ``HEAD``), and only a ``POST`` answered with
    ``301`` becomes ``GET``. ``307``/``308`` keep the method and body.
    """
    if status_code in (httpx.codes.SEE_OTHER, httpx.codes.FOUND) and method != "HEAD":
        return "GET"
    if status_code == httpx.codes.MOVED_PERMANENTLY and method == "POST":
        return "GET"
    return method


def _accept_override(headers: Mapping[str, str] | None) -> str | None:
    """Return the ``Accept`` value of the per-call headers, if any.

    Only a per-call override enters the cache key: it can change the
    representation a URL answers with (content negotiation). Client-wide
    defaults in ``_default_headers`` apply to every request of one client,
    so they cannot split one URL between two bodies and stay out of the
    key. Auth headers never enter the key.
    """
    if headers:
        for name, value in headers.items():
            if name.lower() == "accept":
                return value
    return None


def _retry_after_seconds(response: httpx.Response) -> float | None:
    """Return the Retry-After delay in seconds, or ``None`` when absent or unparseable."""
    header = response.headers.get("Retry-After")
    if header is None:
        return None
    header = header.strip()
    try:
        seconds = float(header)
    except ValueError:
        pass
    else:
        return max(0.0, seconds) if math.isfinite(seconds) else None
    try:
        when = parsedate_to_datetime(header)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - datetime.now(UTC)).total_seconds())


def _error_body(response: httpx.Response) -> Any:
    """Return the parsed JSON body of an error response, or ``None``."""
    try:
        return response.json()
    except Exception:
        return None


def _error_for_status(
    response: httpx.Response,
    *,
    redacted_query_params: Collection[str] = (),
) -> BibliofabricError:
    """Map an error status to the bibliofabric exception hierarchy."""
    status = response.status_code
    message = f"API request failed with status {status}"
    body = _error_body(response)
    if status == HTTPStatus.NOT_FOUND:
        return NotFoundError(
            message,
            body=body,
            response=response,
            redacted_query_params=redacted_query_params,
        )
    if status == HTTPStatus.TOO_MANY_REQUESTS:
        return RateLimitError(
            message,
            body=body,
            retry_after=_retry_after_seconds(response),
            response=response,
            redacted_query_params=redacted_query_params,
        )
    if status in (
        HTTPStatus.FORBIDDEN,
        HTTPStatus.METHOD_NOT_ALLOWED,
    ) and looks_like_challenge(response):
        return BlockedError(
            f"API answered a bot challenge (status {status})",
            body=body,
            response=response,
            redacted_query_params=redacted_query_params,
        )
    if status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
        return AuthError(
            message,
            body=body,
            response=response,
            redacted_query_params=redacted_query_params,
        )
    return APIError(
        message,
        body=body,
        response=response,
        redacted_query_params=redacted_query_params,
    )


class _RetryAfterWait(tenacity.wait.wait_base):
    """Retry-After when the server sent one, else jittered exponential backoff.

    The server-sent delay is honored exactly, even above ``max_retry_wait``.
    Only the exponential backoff is capped at ``max_retry_wait``. When
    ``max_retry_timeout`` is set, a single wait cannot exceed the remaining
    retry timeout budget.
    """

    def __init__(
        self, max_retry_wait: float, max_retry_timeout: float | None = None
    ) -> None:
        self._backoff = wait_random_exponential(multiplier=1, max=max_retry_wait)
        self._max_retry_timeout = max_retry_timeout

    def __call__(self, retry_state: tenacity.RetryCallState) -> float:
        outcome = retry_state.outcome
        exception = outcome.exception() if outcome is not None else None
        response = getattr(exception, "response", None)
        delay: float | None = None
        if isinstance(response, httpx.Response):
            delay = _retry_after_seconds(response)
        if delay is None:
            delay = self._backoff(retry_state)
        if self._max_retry_timeout is not None:
            elapsed = retry_state.seconds_since_start or 0.0
            remaining = max(0.0, self._max_retry_timeout - elapsed)
            delay = min(delay, remaining)
        return delay


_UPLOAD_CHUNK_SIZE = 65_536


def _open_read_binary(path: Path) -> BinaryIO:
    """Open ``path`` for binary reading with a narrowed ``BinaryIO`` return type."""
    return path.open("rb")


class _FileStream(httpx.AsyncByteStream):
    """File-backed byte stream that reads fixed-size chunks in a worker thread.

    Each iteration opens the file from byte zero so retries and 401 token
    refreshes replay the upload cleanly without buffering the file in memory.
    """

    def __init__(self, path: Path, *, chunk_size: int = _UPLOAD_CHUNK_SIZE) -> None:
        self._path = path
        self._chunk_size = chunk_size

    def clone(self) -> Self:
        """Return a fresh stream positioned at byte zero of the same file."""
        return type(self)(self._path, chunk_size=self._chunk_size)

    async def __aiter__(self) -> AsyncIterator[bytes]:
        handle = await run_in_thread(_open_read_binary, self._path)
        try:
            while chunk := await run_in_thread(handle.read, self._chunk_size):
                yield chunk
        finally:
            await run_in_thread(handle.close)


async def _write_body(
    response: httpx.Response,
    target: Path,
    *,
    hasher: Any | None = None,
) -> None:
    """Write a streamed response body to a new file at ``target``.

    Chunk writes and optional incremental checksum updates run in a worker
    thread, so disk speed and hashing never block the event loop.
    """

    def _write_chunk(handle: BinaryIO, chunk: bytes) -> None:
        handle.write(chunk)
        if hasher is not None:
            hasher.update(chunk)

    handle = await run_in_thread(target.open, "xb")
    try:
        async for chunk in response.aiter_bytes():
            await run_in_thread(_write_chunk, handle, chunk)
    finally:
        await run_in_thread(handle.close)


def _declared_length(response: httpx.Response) -> int | None:
    """Return the byte count the server announced for a download, or ``None``.

    httpx decodes a compressed transfer, so a ``Content-Encoding`` makes the
    announced length incomparable with the bytes that reach the file.
    """
    encoding = response.headers.get("Content-Encoding", "identity").strip().lower()
    if encoding not in ("", "identity"):
        return None
    try:
        return int(response.headers["Content-Length"])
    except (KeyError, ValueError):
        return None


#: Process-wide pacing state shared by clients built with
#: ``shared_pacing`` and the same source, credential, and pacing settings.
#: Values are weak, so the shared state dies with the last client of its key.
_SHARED_LIMITERS: WeakValueDictionary[tuple[str, str, str, str], Limiter] = (
    WeakValueDictionary()
)

#: Origin gates of ``shared_pacing`` clients, keyed by origin and credential.
#: Values are weak, so a gate dies with the last client that registered it,
#: which holds the only strong reference.
_ORIGIN_GATES: WeakValueDictionary[
    tuple[tuple[str, str, int | None], str], OriginGate
] = WeakValueDictionary()


def _pacing_identity(auth: Any) -> str:
    """Return the credential identity that keys shared pacing state.

    Strategies expose ``credential_id()``; a custom strategy without it
    falls back to its class name, so two instances never share by accident.
    """
    method = getattr(auth, "credential_id", None)
    if callable(method):
        return str(method())
    return f"{type(auth).__module__}.{type(auth).__qualname__}"


def _shared_limiter_key(
    cls_name: str,
    base_url: str,
    auth: Any,
    settings: BaseApiSettings,
    rate_limits: dict[str, float | None],
    window_limits: dict[str, tuple[int, float]],
) -> tuple[str, str, str, str]:
    """Return the registry key of a client's shared pacing state.

    Two clients share state only when this key is equal, so a different
    credential or different pacing settings never merge.
    """
    pace = (
        settings.max_requests_per_second,
        settings.max_concurrency,
        settings.max_requests_per_window,
        settings.window_seconds,
        settings.quota_exceeded,
        settings.max_quota_wait,
        tuple(sorted(rate_limits.items())),
        tuple(sorted(window_limits.items())),
    )
    return (
        cls_name,
        base_url,
        _pacing_identity(auth),
        repr(pace),
    )


class BaseApiClient:
    """Generic HTTP client; subclass per API with base_url and unwrapper."""

    quota_headers: ClassVar[tuple[str, str, str] | None] = None
    """Response headers ``(limit, remaining, reset)`` the client watches for quota state.

    ``None`` (the default) disables the hook. When set, every response's
    headers are read (names are case-insensitive); a ``remaining`` value of
    zero or less latches an exhausted-quota hold for the request's rate class,
    and the limiter then waits out the reset before the next send of that
    class (see :attr:`quota_reset_epoch` and the ``quota_exceeded`` and
    ``max_quota_wait`` settings). Missing or unparseable headers are ignored.
    """
    quota_reset_epoch: ClassVar[bool] = True
    """Whether the reset header carries a Unix epoch timestamp (``True``) or seconds until the reset (``False``).

    Set it explicitly on every subclass that sets :attr:`quota_headers`.
    """

    def __init__(
        self,
        *,
        base_url: str,
        settings: BaseApiSettings,
        unwrapper: ResponseUnwrapper | None = None,
        auth: AuthStrategy | None = None,
        auth_origins: Collection[str] | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._settings = settings
        self._auth: AuthStrategy = auth if auth is not None else NoAuth()
        base_origin = _origin(httpx.URL(self._base_url))
        extra_origins = (
            (_origin(httpx.URL(origin)) for origin in auth_origins)
            if auth_origins is not None
            else ()
        )
        self._auth_origins: frozenset[tuple[str, str, int | None]] = frozenset(
            (base_origin, *extra_origins)
        )
        self._unwrapper = unwrapper if unwrapper is not None else NullUnwrapper()
        rate_limits: dict[str, float | None] = {
            "default": settings.max_requests_per_second
        }
        rate_limits.update(settings.rate_limits)
        window_limits: dict[str, tuple[int, float]] = dict(settings.window_limits)
        if (
            settings.max_requests_per_window is not None
            and settings.window_seconds is not None
            and "default" not in window_limits
        ):
            window_limits["default"] = (
                settings.max_requests_per_window,
                settings.window_seconds,
            )
        if settings.shared_pacing:
            key = _shared_limiter_key(
                type(self).__qualname__,
                self._base_url,
                self._auth,
                settings,
                rate_limits,
                window_limits,
            )
            shared = _SHARED_LIMITERS.get(key)
            if shared is not None:
                self._limiter = shared
            else:
                self._limiter = Limiter(
                    rate_limits,
                    settings.max_concurrency,
                    window_limits,
                    quota_policy=settings.quota_exceeded,
                    max_quota_wait=settings.max_quota_wait,
                )
                _SHARED_LIMITERS[key] = self._limiter
        else:
            self._limiter = Limiter(
                rate_limits,
                settings.max_concurrency,
                window_limits,
                quota_policy=settings.quota_exceeded,
                max_quota_wait=settings.max_quota_wait,
            )
        # A shared client waits at the gate of every origin it sends to, so
        # it carries its credential identity. Other clients skip the lookup.
        self._credential_id: str | None = None
        self._origin_gate: OriginGate | None = None
        if settings.shared_pacing:
            credential = _pacing_identity(self._auth)
            self._credential_id = credential
            rate = settings.max_requests_per_second
            if rate is not None:
                key = (_origin(httpx.URL(self._base_url)), credential)
                gate = _ORIGIN_GATES.get(key)
                if gate is None:
                    gate = OriginGate(1.0 / rate)
                    _ORIGIN_GATES[key] = gate
                else:
                    gate.tighten(1.0 / rate)
                self._origin_gate = gate
        self._response_listeners: list[Callable[[httpx.Response], None]] = []
        self._cache_hit_listeners: list[Callable[[httpx.Request], None]] = []
        self._cache: ResponseCache | None = cache
        self._owns_cache = False
        if self._cache is None and settings.cache_enabled:
            path = settings.cache_sqlite_path
            self._cache = SqliteCache(path) if path is not None else MemoryCache()
            self._owns_cache = True
        self._cache_ttl = float(settings.cache_ttl)
        self._should_close_client = http_client is None
        self._http_client = (
            http_client if http_client is not None else self._create_http_client()
        )

    @property
    def base_url(self) -> str:
        """The normalized base URL this client sends requests to."""
        return self._base_url

    @property
    def settings(self) -> BaseApiSettings:
        """The settings this client was built with."""
        return self._settings

    @property
    def _default_headers(self) -> Mapping[str, str]:
        """Headers sent with every request; per-call ``headers`` entries win.

        Override to pin one representation for a whole API, for example
        ``{"Accept": "application/vnd.orcid+json"}`` for ORCID, whose default
        is XML.
        """
        return {}

    @property
    def _redacted_query_params(self) -> frozenset[str]:
        return frozenset(getattr(self._auth, "redacted_query_params", ()))

    @property
    def _redacted_headers(self) -> frozenset[str]:
        return frozenset(getattr(self._auth, "redacted_headers", ()))

    def _sanitize_url(self, value: object) -> str:
        return sanitize_url(value, extra_params=self._redacted_query_params)

    def _sanitize_headers(self, headers: Mapping[str, str]) -> dict[str, str]:
        return sanitize_headers(headers, extra_headers=self._redacted_headers)

    def _should_authenticate(self, url: httpx.URL) -> bool:
        """Whether ``self._auth`` applies to ``url`` (base origin or allowlisted origins)."""
        return _origin(url) in self._auth_origins

    def _invalidate_auth_token(self, request: httpx.Request) -> bool:
        """Ask the auth strategy to drop its cached token; ``True`` when it can.

        The failed token is the ``Authorization`` header value without the
        ``Bearer `` scheme, so the strategy clears its cache only when it
        still holds exactly that token (two concurrent 401s must not drop a
        token another request has already replaced).
        """
        invalidate = getattr(self._auth, "invalidate_token", None)
        if not callable(invalidate):
            return False
        header = request.headers.get("Authorization")
        failed = header.removeprefix("Bearer ") if header is not None else None
        invalidate(failed)
        return True

    def _create_http_client(self) -> httpx.AsyncClient:
        timeout: float | httpx.Timeout = (
            httpx.Timeout(
                self._settings.timeout,
                connect=self._settings.connect_timeout,
            )
            if self._settings.connect_timeout is not None
            else self._settings.timeout
        )
        limits = httpx.Limits(
            max_connections=max(20, self._settings.max_concurrency * 2),
            max_keepalive_connections=max(10, self._settings.max_concurrency),
        )
        return httpx.AsyncClient(
            base_url=self._base_url,
            timeout=timeout,
            limits=limits,
            follow_redirects=self._settings.follow_redirects,
            headers={"User-Agent": self._settings.effective_user_agent()},
        )

    def _rate_class(self, request: httpx.Request) -> str:
        """Return the request's rate class for the limiter.

        The default puts every request in the ``"default"`` class, paced at
        ``max_requests_per_second``. Override to route requests into the
        classes declared in ``BaseApiSettings.rate_limits``.
        """
        return "default"

    def _now_epoch(self) -> float:
        """Wall-clock seconds used to turn epoch quota resets into waits."""
        return time.time()

    def _observe_quota(self, request: httpx.Request, response: httpx.Response) -> None:
        """Read the quota headers of ``response`` and update the limiter's hold.

        Does nothing unless :attr:`quota_headers` names the header trio. A
        missing or unparseable ``remaining`` header leaves the hold unchanged;
        an unparseable or non-finite ``reset`` header is treated as "no usable
        reset time". The reset is stored relative to now, so epoch resets
        subtract :meth:`_now_epoch`.
        """
        spec = type(self).quota_headers
        if spec is None:
            return
        _limit_name, remaining_name, reset_name = spec
        remaining_raw = response.headers.get(remaining_name)
        if remaining_raw is None:
            return
        try:
            remaining = float(remaining_raw)
        except ValueError:
            return
        if not math.isfinite(remaining):
            return
        reset_in: float | None = None
        reset_raw = response.headers.get(reset_name)
        if reset_raw is not None:
            try:
                reset_value = float(reset_raw)
            except ValueError:
                reset_value = None
            if reset_value is not None and math.isfinite(reset_value):
                if type(self).quota_reset_epoch:
                    reset_in = reset_value - self._now_epoch()
                else:
                    reset_in = reset_value
        self._limiter.update_quota(
            self._rate_class(request),
            remaining=remaining,
            reset_in=reset_in,
        )

    def _on_response(self, response: httpx.Response) -> None:
        """Hook invoked after every HTTP response, before status errors raise.

        Override to inspect rate-limit headers, response timings, or telemetry.
        """

    def _map_error(self, error: BibliofabricError) -> BibliofabricError:
        """Hook invoked on every mapped status error before it raises.

        Override to replace one mapped error with a more specific subclass,
        for example a retired-API error for a status the API answers when
        its version is gone. Return the error unchanged to keep it.
        """
        return error

    def add_response_listener(self, listener: Callable[[httpx.Response], None]) -> None:
        """Call ``listener`` with every HTTP response, before status errors raise.

        Listeners run after :meth:`_on_response`, once per sent request;
        the final response of a redirect chain carries the earlier hops in
        ``response.history``, and the intermediate hops themselves do not
        invoke listeners. A non-streamed response arrives with its body
        read, so ``response.content`` holds the bytes as received. A
        streamed response arrives unread, except a streamed response with a
        status of 400 or above, whose body is read first so a listener can
        inspect the error payload. Quota headers are observed before the
        listeners run. Use a listener to keep the raw payloads behind
        parsed models, for example to store them for audit. Remove a
        listener with :meth:`remove_response_listener`; closing the client
        with :meth:`aclose` clears the list.

        When caching is on, a ``GET`` answered from a fresh cache entry
        sends nothing, so no listener runs for it: the listener cannot
        observe responses that never left the process. A revalidation does
        send a request, and its real response (a ``304`` when the cached
        body is still current, or a ``200`` when it changed) reaches the
        listeners like any other sent response, even though a ``304``
        answers the caller with the cached ``200``.
        """
        self._response_listeners.append(listener)

    def remove_response_listener(
        self, listener: Callable[[httpx.Response], None]
    ) -> None:
        """Remove a listener added with :meth:`add_response_listener`.

        Raises ``ValueError`` when the listener is not registered.
        """
        self._response_listeners.remove(listener)

    def add_cache_hit_listener(self, listener: Callable[[httpx.Request], None]) -> None:
        """Call ``listener`` once per request answered from a fresh cache entry.

        The listener receives the request the client would have sent, with
        its URL and headers sanitized the same way the logs redact them, so
        a query-parameter API key or an ``Authorization`` header never
        reaches the listener. Nothing is sent for such a request; the hook
        exists to observe cache hits (for example to count them or to keep
        hit metrics without wrapping the cache). A stale entry that gets
        revalidated does send a request, and its real response reaches
        :meth:`add_response_listener` listeners instead. Remove a listener
        with :meth:`remove_cache_hit_listener`; closing the client with
        :meth:`aclose` clears the list.
        """
        self._cache_hit_listeners.append(listener)

    def remove_cache_hit_listener(
        self, listener: Callable[[httpx.Request], None]
    ) -> None:
        """Remove a listener added with :meth:`add_cache_hit_listener`.

        Raises ``ValueError`` when the listener is not registered.
        """
        self._cache_hit_listeners.remove(listener)

    def _notify_cache_hit_listeners(self, request: httpx.Request) -> None:
        """Call every cache-hit listener with a sanitized request copy.

        The copy is built only when a listener is registered. A listener
        failure is wrapped in ``_ListenerFailure`` like a response-listener
        failure, so the retry policy never treats it as a transport fault.
        """
        if not self._cache_hit_listeners:
            return
        sanitized = httpx.Request(
            request.method,
            self._sanitize_url(str(request.url)),
            headers=self._sanitize_headers(request.headers),
        )
        for listener in tuple(self._cache_hit_listeners):
            try:
                listener(sanitized)
            except BaseException as exc:
                raise _ListenerFailure(exc) from exc

    def _notify_listeners(self, response: httpx.Response) -> None:
        """Call every response listener, isolating a listener failure.

        The listeners are snapshotted first, so a listener that registers
        or removes listeners during the call cannot skip or double-visit
        the others. A listener exception is wrapped in ``_ListenerFailure``
        so the ``httpx`` request mapping and the retry policy never treat
        it as a transport fault; the wrapper is unwrapped and the original
        exception re-raised before the error leaves :meth:`_send_and_map`.
        """
        for listener in tuple(self._response_listeners):
            try:
                listener(response)
            except BaseException as exc:
                raise _ListenerFailure(exc) from exc

    def _cache_key_for(
        self, method: str, request: httpx.Request, media_type: str | None = None
    ) -> str:
        """Cache key for one request: method, credential-free URL, and media type."""
        return cache_key(method, self._sanitize_url(str(request.url)), media_type)

    def _response_from_cache(
        self, entry: CacheEntry, request: httpx.Request
    ) -> httpx.Response:
        """Rebuild the stored response; the caller sees the cached ``200`` again.

        The body is stored decoded, so the wire-encoding headers are dropped:
        a kept ``Content-Encoding: gzip`` makes httpx decode the body twice.
        Entries written before 0.19.1 still carry those headers.
        """
        return httpx.Response(
            entry.status,
            headers=httpx.Headers(_without_wire_headers(entry.headers)),
            content=entry.body,
            request=request,
        )

    def _entry_from_response(
        self, request: httpx.Request, response: httpx.Response
    ) -> CacheEntry | None:
        """Build the entry stored for a successful non-streamed ``GET`` response.

        Returns ``None`` when ``Vary: *`` or a sensitive header listed in
        ``Vary`` makes the response uncacheable.
        """
        vary = extract_vary(
            response.headers.get_list("vary"),
            request.headers,
            sensitive_headers=self._redacted_headers,
        )
        if vary is None:
            return None
        now = cache_module.epoch_now()
        last_modified = response.headers.get("Last-Modified")
        expires_at = compute_expires_at(
            stored_at=now,
            default_ttl=self._cache_ttl,
            cache_control=response.headers.get("Cache-Control"),
            expires=response.headers.get("Expires"),
            date=response.headers.get("Date"),
            last_modified=last_modified,
        )
        return CacheEntry(
            url=self._sanitize_url(str(request.url)),
            status=response.status_code,
            headers=_without_wire_headers(tuple(response.headers.items())),
            body=response.content,
            etag=response.headers.get("ETag"),
            last_modified=last_modified,
            stored_at=now,
            expires_at=expires_at,
            vary=vary,
        )

    def _cache_revalidated_entry(
        self, stored: CacheEntry, request: httpx.Request, response: httpx.Response
    ) -> CacheEntry | None:
        """Refresh a stale entry after a ``304``: keep the body, adopt new headers.

        The ``304`` headers may carry a new ``ETag``, ``Last-Modified``,
        ``Cache-Control``, ``Expires``, ``Date``, or ``Vary``; the stored
        headers keep their other values, and freshness is recomputed. Returns
        ``None`` when the ``304`` adds an uncacheable ``Vary`` (such as
        ``Vary: *`` or a sensitive credential header).
        """
        vary_headers = response.headers.get_list("vary")
        if vary_headers:
            vary = extract_vary(
                vary_headers,
                request.headers,
                sensitive_headers=self._redacted_headers,
            )
            if vary is None:
                return None
        else:
            vary = stored.vary
        now = cache_module.epoch_now()
        updated_names = {
            name.lower()
            for name in (
                "etag",
                "last-modified",
                "cache-control",
                "expires",
                "date",
                "vary",
            )
            if name in response.headers
        }
        updated_names.update(("etag", "last-modified"))
        headers = [
            (name, value)
            for name, value in stored.headers
            if name.lower() not in updated_names
        ]
        etag = response.headers.get("ETag", stored.etag)
        last_modified = response.headers.get("Last-Modified", stored.last_modified)
        if etag is not None:
            headers.append(("ETag", etag))
        if last_modified is not None:
            headers.append(("Last-Modified", last_modified))
        for header_name in ("Cache-Control", "Expires", "Date"):
            header_val = response.headers.get(header_name)
            if header_val is not None:
                headers.append((header_name, header_val))
        headers.extend(("Vary", vary_val) for vary_val in vary_headers)
        expires_at = compute_expires_at(
            stored_at=now,
            default_ttl=self._cache_ttl,
            cache_control=response.headers.get("Cache-Control"),
            expires=response.headers.get("Expires"),
            date=response.headers.get("Date"),
            last_modified=last_modified,
        )
        return CacheEntry(
            url=stored.url,
            status=stored.status,
            headers=tuple(headers),
            body=stored.body,
            etag=etag,
            last_modified=last_modified,
            stored_at=now,
            expires_at=expires_at,
            vary=vary,
        )

    async def _run_cache[R](
        self,
        cache: ResponseCache,
        fn: Callable[..., R],
        /,
        *args: Any,
        **kwargs: Any,
    ) -> R:
        """Run a cache call directly for ``MemoryCache`` or in a worker thread.

        ``MemoryCache`` is a short in-memory dictionary operation, so calling
        it directly avoids thread-dispatch overhead. ``SqliteCache`` and custom
        :class:`~bibliofabric.cache.ResponseCache` implementations may perform
        compression, disk I/O, or lock waits, so they run via
        :func:`run_in_thread`.
        """
        if isinstance(cache, MemoryCache):
            return fn(*args, **kwargs)
        return await run_in_thread(fn, *args, **kwargs)

    async def _cache_update(
        self,
        key: str,
        stored: CacheEntry | None,
        request: httpx.Request,
        response: httpx.Response,
    ) -> httpx.Response:
        """Fold a sent response back into the cache and decide what the caller sees.

        A ``304`` to a conditional request refreshes the stored entry and the
        caller receives the stored ``200`` response; a ``304`` that carries
        ``Cache-Control: no-store`` or an uncacheable ``Vary`` evicts the entry
        instead. A ``200`` without ``no-store`` (and without an uncacheable
        ``Vary``) replaces the entry, so a response that changed reaches both
        the caller and later cache reads.
        """
        cache = self._cache
        if cache is None:  # pragma: no cover - reached only when caching was on
            return response
        if response.status_code == HTTPStatus.NOT_MODIFIED and stored is not None:
            if is_no_store(response.headers.get("Cache-Control")):
                await self._run_cache(cache, cache.evict, key)
            else:
                refreshed = self._cache_revalidated_entry(stored, request, response)
                if refreshed is None:
                    await self._run_cache(cache, cache.evict, key)
                else:
                    await self._run_cache(cache, cache.put, key, refreshed)
            return self._response_from_cache(stored, request)
        if response.status_code == HTTPStatus.OK and not is_no_store(
            response.headers.get("Cache-Control")
        ):
            entry = self._entry_from_response(request, response)
            if entry is not None:
                await self._run_cache(cache, cache.put, key, entry)
        return response

    def _is_retryable(self, response: httpx.Response) -> bool:
        """Whether a response should be retried.

        Override to veto retries for statuses the default treats as transient,
        for example OpenAlex 429s with ``reason: "daily_budget"``.
        """
        return response.status_code in RETRYABLE_STATUS_CODES

    def _should_retry(
        self,
        retry_state: tenacity.RetryCallState,
        *,
        retry: bool | None = None,
    ) -> bool:
        if retry is False or not retries_enabled():
            return False
        outcome = retry_state.outcome
        if outcome is None or not outcome.failed:
            return False
        exception = outcome.exception()
        if retry is None:
            try:
                request = getattr(exception, "request", None)
            except RuntimeError:
                # httpx raises when a RequestError carries no request, which
                # a response listener's exception may not have set.
                request = None
            if request is None and retry_state.args:
                candidate = retry_state.args[0]
                if isinstance(candidate, httpx.Request):
                    request = candidate
            if (
                isinstance(request, httpx.Request)
                and request.method.upper() not in IDEMPOTENT_METHODS
            ):
                return False
        if isinstance(exception, TimeoutError | NetworkError):
            return True
        if isinstance(exception, APIError):
            response = exception.response
            return response is not None and self._is_retryable(response)
        return False

    def _parse_body(self, response: httpx.Response) -> Any:
        """Decode a JSON response body, raising :class:`APIError` on invalid JSON."""
        try:
            return response.json()
        except ValueError as error:
            if looks_like_challenge(response):
                raise BlockedError(
                    f"API answered a bot challenge instead of JSON "
                    f"(status {response.status_code})",
                    response=response,
                    redacted_query_params=self._redacted_query_params,
                ) from error
            raise APIError(
                f"API returned invalid JSON (status {response.status_code}): {error}",
                response=response,
                redacted_query_params=self._redacted_query_params,
            ) from error

    def _clone_request(self, request: httpx.Request) -> httpx.Request:
        """Create a fresh ``httpx.Request`` copy so retries never mutate prior attempts."""
        if isinstance(request.stream, _FileStream):
            return httpx.Request(
                request.method,
                request.url,
                headers=request.headers.copy(),
                stream=request.stream.clone(),
                extensions=dict(request.extensions),
            )
        try:
            content = request.content
        except httpx.RequestNotRead:
            return httpx.Request(
                request.method,
                request.url,
                headers=request.headers.copy(),
                stream=request.stream,
                extensions=dict(request.extensions),
            )
        return httpx.Request(
            request.method,
            request.url,
            headers=request.headers.copy(),
            content=content,
            extensions=dict(request.extensions),
        )

    async def _send_and_map(
        self,
        template: httpx.Request,
        *,
        streaming: bool,
        follow_redirects: bool | None = None,
        timeout: Any = httpx.USE_CLIENT_DEFAULT,
        refresh_auth: bool = True,
    ) -> AsyncGenerator[tuple[httpx.Response, bool]]:
        """Authenticate, pace, send one attempt, and map the result.

        Shared by :meth:`request` and :meth:`stream`: it clones ``template``,
        authenticates it when the request targets the client's base origin
        (or an explicitly allowlisted auth origin), logs the sanitized send,
        applies the limiter and then, for a ``shared_pacing`` client, the gate
        of the request's origin, follows redirects (``streaming`` picks the
        streamed send), maps the httpx exception families to typed errors, logs
        the response, and invokes :meth:`_on_response`. A 401 whose token can
        be invalidated yields ``(response, True)`` so the caller retries once
        with a fresh token; an error status raises the mapped
        :class:`BibliofabricError`; otherwise it yields ``(response,
        False)``. For ``streaming=True`` the response stays open while the
        caller consumes the yielded body.
        """
        follow = (
            httpx.USE_CLIENT_DEFAULT if follow_redirects is None else follow_redirects
        )
        request = self._clone_request(template)
        authenticated = self._should_authenticate(request.url)
        if authenticated:
            await self._auth.async_authenticate(request)
        logger.debug(
            "Sending request: %s %s",
            request.method,
            self._sanitize_url(request.url),
        )
        logger.debug("Request headers: %s", self._sanitize_headers(request.headers))
        await self._limiter.acquire(self._rate_class(request))
        try:
            if self._credential_id is not None:
                gate = _ORIGIN_GATES.get((_origin(request.url), self._credential_id))
                if gate is not None:
                    await gate.wait()
            if streaming:
                async with self._stream_following(
                    request, template, follow, timeout
                ) as response:
                    async for item in self._map_attempt(
                        request,
                        response,
                        streaming=True,
                        refresh_auth=refresh_auth and authenticated,
                    ):
                        yield item
            else:
                response = await self._send_following(request, template, follow)
                async for item in self._map_attempt(
                    request,
                    response,
                    streaming=False,
                    refresh_auth=refresh_auth and authenticated,
                ):
                    yield item
        except _ListenerFailure as failure:
            # A response listener crashed; its exception is not a transport
            # fault, so it leaves unwrapped and never triggers a retry.
            raise failure.exc from failure.exc
        except httpx.TooManyRedirects as error:
            err_req = getattr(error, "request", None) or request
            raise NetworkError(
                f"Exceeded the redirect limit for {self._sanitize_url(err_req.url)}.",
                request=err_req,
                redacted_query_params=self._redacted_query_params,
            ) from error
        except httpx.TimeoutException as error:
            err_req = getattr(error, "request", None) or request
            raise TimeoutError(
                f"Request timed out: {self._sanitize_url(err_req.url)}",
                request=err_req,
                redacted_query_params=self._redacted_query_params,
            ) from error
        except httpx.RequestError as error:
            err_req = getattr(error, "request", None) or request
            raise NetworkError(
                f"Request failed for {self._sanitize_url(err_req.url)}: "
                f"{self._sanitize_url(error)}",
                request=err_req,
                redacted_query_params=self._redacted_query_params,
            ) from error
        finally:
            self._limiter.release()

    async def _map_attempt(
        self,
        request: httpx.Request,
        response: httpx.Response,
        *,
        streaming: bool,
        refresh_auth: bool,
    ) -> AsyncGenerator[tuple[httpx.Response, bool]]:
        """Log, inspect, and map one sent response; yield ``(response, refresh)``."""
        logger.debug(
            "Received response: %s for %s",
            response.status_code,
            self._sanitize_url(request.url),
        )
        self._on_response(response)
        self._observe_quota(request, response)
        if (
            streaming
            and response.status_code >= HTTPStatus.BAD_REQUEST
            and not response.is_stream_consumed
        ):
            # Read the error body before the listeners run, so a listener
            # can inspect the payload the status mapping is about to use.
            await response.aread()
        self._notify_listeners(response)
        if (
            response.status_code
            in (HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.SERVICE_UNAVAILABLE)
            and (delay := _retry_after_seconds(response)) is not None
        ):
            # Latch a class-wide cooldown so concurrent tasks of this client
            # wait out the same Retry-After instead of hitting the upstream.
            # Bound the cooldown by max_retry_timeout so a configured retry
            # budget cannot be defeated by limiter pacing on the next attempt.
            if self._settings.max_retry_timeout is not None:
                delay = min(delay, self._settings.max_retry_timeout)
            self._limiter.defer(self._rate_class(request), delay)
        if (
            response.status_code == HTTPStatus.UNAUTHORIZED
            and refresh_auth
            # After a hop to another origin the 401 is not about our token.
            and all(
                _same_origin(hop.request.url, request.url)
                for hop in (*response.history, response)
            )
            and self._invalidate_auth_token(request)
        ):
            logger.debug(
                "Received 401 for %s; invalidating cached token and retrying once",
                self._sanitize_url(request.url),
            )
            yield response, True
            return
        if response.status_code >= HTTPStatus.BAD_REQUEST:
            raise self._map_error(
                _error_for_status(
                    response,
                    redacted_query_params=self._redacted_query_params,
                )
            )
        yield response, False

    def _latch_backoff(
        self, retry_state: tenacity.RetryCallState, rate_class: str
    ) -> None:
        """Hold ``rate_class`` for the backoff of a 429 that sent no ``Retry-After``.

        The backoff is random, so its value is known only once tenacity
        drew it; tenacity calls this right before that wait starts. The
        concurrent requests of the class then wait out the same delay, as
        they do for a server-sent Retry-After.
        """
        outcome = retry_state.outcome
        error = outcome.exception() if outcome is not None else None
        response = getattr(error, "response", None)
        if (
            isinstance(response, httpx.Response)
            and response.status_code == HTTPStatus.TOO_MANY_REQUESTS
            and _retry_after_seconds(response) is None
            and retry_state.next_action is not None
        ):
            self._limiter.defer(rate_class, retry_state.next_action.sleep)

    async def _send_once(
        self, template: httpx.Request, *, follow_redirects: bool | None = None
    ) -> httpx.Response:
        """Authenticate, throttle, send once, refresh token once on 401, and map errors.

        ``follow_redirects`` overrides the client's redirect setting for this
        send; ``None`` keeps the client default. Redirects are followed hop by
        hop so a hop that changes the origin never carries anything the auth
        strategy added (see :meth:`_redirect_request`).
        """
        for attempt in range(2):
            send = self._send_and_map(
                template,
                streaming=False,
                follow_redirects=follow_redirects,
                refresh_auth=attempt == 0,
            )
            try:
                async for response, refresh in send:
                    if refresh:
                        break
                    return response
            finally:
                await send.aclose()
        raise RuntimeError(
            "Unreachable: token refresh loop exhausted"
        )  # pragma: no cover

    def _wants_following(self, follow: Any) -> bool:
        """Whether a send should follow redirects (the client default decides on ``None``)."""
        if follow is httpx.USE_CLIENT_DEFAULT:
            return bool(self._http_client.follow_redirects)
        return bool(follow)

    async def _send_following(
        self, request: httpx.Request, template: httpx.Request, follow: Any
    ) -> httpx.Response:
        """Send ``request``, following redirects hop by hop when wanted.

        Each hop is sent with ``follow_redirects=False`` and rebuilt through
        :meth:`_redirect_request`, so the header and query-parameter rule for
        cross-origin hops applies to every redirect chain sent by this client.
        """
        if not self._wants_following(follow):
            return await self._http_client.send(request, follow_redirects=False)
        history: list[httpx.Response] = []
        while True:
            response = await self._http_client.send(request, follow_redirects=False)
            redirect = (
                self._redirect_request(request, template, response)
                if response.has_redirect_location
                else None
            )
            if redirect is None:
                response.history = history
                return response
            await response.aread()
            history.append(response)
            if len(history) > self._http_client.max_redirects:
                raise httpx.TooManyRedirects(
                    "Exceeded maximum allowed redirects.", request=request
                )
            request = redirect

    def _redirect_request(
        self,
        request: httpx.Request,
        template: httpx.Request,
        response: httpx.Response,
    ) -> httpx.Request | None:
        """Build the next request of a redirect chain, or ``None`` to stop.

        A same-origin hop (scheme, host, and port unchanged) keeps the
        authenticated request, a query-parameter credential included. A hop
        that changes the origin is rebuilt from ``template``, which carries only caller-owned headers and parameters,
        so no header or query parameter an auth strategy added crosses to
        another host. httpx by itself strips only ``Authorization``,
        ``Cookie``, and ``Proxy-Authorization`` from cross-origin redirects,
        which would leak ``HeaderAuth`` and query-parameter credentials.
        As with httpx's own redirect handling, the client's cookie jar fills
        the ``Cookie`` header of every hop with the cookies for its host.
        """
        location = response.headers.get("Location")
        if location is None:
            return None
        try:
            url = httpx.URL(location)
        except httpx.InvalidURL as error:
            raise httpx.RemoteProtocolError(
                f"Invalid URL in location header: {error}.", request=request
            ) from None
        if url.is_relative_url:
            url = request.url.join(url)
        url = url.copy_with(fragment=None)
        method = _redirect_method(request.method, response.status_code)
        cross_origin = not _same_origin(url, request.url)
        if not cross_origin:
            # Location seldom repeats a credential the auth strategy put in
            # the query, and the request headers alone do not carry it.
            credential = httpx.QueryParams(
                {
                    name: request.url.params[name]
                    for name in self._redacted_query_params
                    if name in request.url.params
                    and name not in template.url.params
                    and name not in url.params
                }
            )
            if credential:
                # Appended, so the encoding of the Location query survives.
                query = b"&".join(filter(None, (url.query, str(credential).encode())))
                url = url.copy_with(query=query)
        source = template if cross_origin else request
        headers = httpx.Headers(source.headers)
        if cross_origin:
            headers.pop("Authorization", None)
            headers.pop("Cookie", None)
            headers.pop("Proxy-Authorization", None)
            headers["Host"] = url.netloc.decode("ascii")
        if method in ("GET", "HEAD") and source.method != method:
            headers.pop("Content-Length", None)
            headers.pop("Transfer-Encoding", None)
            headers.pop("Content-Type", None)
            next_request = httpx.Request(
                method,
                url,
                headers=headers,
                content=None,
                extensions=dict(source.extensions),
            )
        elif isinstance(source.stream, _FileStream):
            next_request = httpx.Request(
                method,
                url,
                headers=headers,
                stream=source.stream.clone(),
                extensions=dict(source.extensions),
            )
        else:
            try:
                content = source.content
            except httpx.RequestNotRead:
                next_request = httpx.Request(
                    method,
                    url,
                    headers=headers,
                    stream=source.stream,
                    extensions=dict(source.extensions),
                )
            else:
                next_request = httpx.Request(
                    method,
                    url,
                    headers=headers,
                    content=content,
                    extensions=dict(source.extensions),
                )
        self._http_client.cookies.set_cookie_header(next_request)
        return next_request

    def _resolve_url(self, path: str) -> str:
        """Build the request URL from ``self._base_url``.

        Relative paths always join this client's base URL, so a caller-owned
        ``http_client`` with its own ``base_url`` cannot divert traffic away
        from the host this client was configured with. Absolute
        ``http://``/``https://`` paths pass through unchanged.
        """
        if path.startswith(("http://", "https://")):
            return path
        return f"{self._base_url}/{path.lstrip('/')}"

    def _effective_headers(
        self, headers: Mapping[str, str] | None
    ) -> dict[str, str] | None:
        """Return ``headers`` with ``_default_headers`` and the client UA rule applied.

        Precedence: per-call ``headers``, then ``_default_headers``, then the
        fallback ``User-Agent`` injected for a caller-owned client whose UA is
        missing or ``python-httpx/...``. Applying ``_default_headers`` before
        the fallback keeps a ``User-Agent`` pinned there authoritative instead
        of silently dropping it.
        """
        request_headers = dict(headers) if headers is not None else None
        defaults = self._default_headers
        if defaults:
            overrides = {key.lower() for key in request_headers or {}}
            request_headers = {
                **{
                    key: value
                    for key, value in defaults.items()
                    if key.lower() not in overrides
                },
                **(request_headers or {}),
            }
        if not self._should_close_client:
            has_explicit_ua = request_headers is not None and any(
                key.lower() == "user-agent" for key in request_headers
            )
            client_ua = self._http_client.headers.get("user-agent", "")
            if not has_explicit_ua and (
                not client_ua or client_ua.startswith("python-httpx/")
            ):
                request_headers = {
                    "User-Agent": self._settings.effective_user_agent(),
                    **(request_headers or {}),
                }
        return request_headers

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any | None = None,
        data: Mapping[str, Any] | None = None,
        content: str | bytes | Path | httpx.AsyncByteStream | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | httpx.Timeout | None = None,
        retry: bool | None = None,
        follow_redirects: bool | None = None,
    ) -> httpx.Response:
        """Send a request with retries and return the response.

        By default (``retry=None``), automatic retries apply only to idempotent
        HTTP methods (``GET``, ``HEAD``, ``OPTIONS``, ``PUT``, ``DELETE``). Pass
        ``retry=True`` to allow retries on non-idempotent methods (such as
        read-only ``POST`` batch APIs), or ``retry=False`` to disable retries
        for this call.

        A 429 that sends no ``Retry-After`` holds the request's rate
        class for the backoff its retry waits, so concurrent requests of
        the class wait too.

        ``follow_redirects=None`` leaves the decision to
        ``settings.follow_redirects``. Pass ``False`` to receive the 3xx
        response itself (for example to read its ``Location`` header), or
        ``True`` to follow a resolver that redirects to another host. When a
        followed redirect changes the origin (scheme, host, or port), the next
        hop drops every header and query parameter the auth strategy added, so
        credentials never reach another host; caller-supplied
        ``Authorization``/``Cookie`` headers are dropped as httpx does.

        Raises on status >= 400: 404 is :class:`NotFoundError`, 429 is
        :class:`RateLimitError`, 401/403 is :class:`AuthError`, other statuses
        are :class:`APIError`. Network failures raise :class:`NetworkError`,
        timeouts :class:`TimeoutError`.

        When caching is on (:attr:`~bibliofabric.config.BaseApiSettings.cache_enabled`
        or a ``cache`` constructor argument), a successful non-streamed
        ``GET`` whose response allows storing is cached under its
        credential-free URL. A fresh entry is returned without a request; a
        stale entry with an ``ETag`` or ``Last-Modified`` is revalidated with
        ``If-None-Match`` / ``If-Modified-Since``, and a ``304`` answers with
        the stored body. See :mod:`bibliofabric.cache` and the caching how-to
        guide.
        """
        request_headers = self._effective_headers(headers)
        stream_body: httpx.AsyncByteStream | None = None
        request_content: str | bytes | httpx.AsyncByteStream | None
        if isinstance(content, Path):
            size = (await run_in_thread(content.stat)).st_size
            if request_headers is None:
                request_headers = {"Content-Length": str(size)}
            elif not any(key.lower() == "content-length" for key in request_headers):
                request_headers = {**request_headers, "Content-Length": str(size)}
            stream_body = _FileStream(content)
            request_content = stream_body
        elif isinstance(content, httpx.AsyncByteStream):
            stream_body = content
            request_content = content
        else:
            request_content = content
        request = self._http_client.build_request(
            method,
            self._resolve_url(path),
            params=params,
            json=json,
            data=data,
            content=request_content,
            headers=request_headers,
            timeout=httpx.USE_CLIENT_DEFAULT if timeout is None else timeout,
        )
        if stream_body is not None:
            request.stream = stream_body
        cache_key_value: str | None = None
        revalidate: CacheEntry | None = None
        if self._cache is not None and method.upper() == "GET":
            cache_key_value = self._cache_key_for(
                method, request, _accept_override(headers)
            )
            entry = await self._run_cache(self._cache, self._cache.get, cache_key_value)
            if entry is not None and vary_matches(entry.vary, request.headers):
                if entry.expires_at > cache_module.epoch_now():
                    logger.debug(
                        "Cache hit (fresh) for %s", self._sanitize_url(entry.url)
                    )
                    self._notify_cache_hit_listeners(request)
                    return self._response_from_cache(entry, request)
                if entry.etag is not None or entry.last_modified is not None:
                    revalidate = entry
                    if entry.etag is not None:
                        request.headers["If-None-Match"] = entry.etag
                    if entry.last_modified is not None:
                        request.headers["If-Modified-Since"] = entry.last_modified
        if retry is False or not retries_enabled():
            response = await self._send_once(request, follow_redirects=follow_redirects)
        else:
            stop: tenacity.stop.stop_base = stop_after_attempt(
                self._settings.max_retries + 1
            )
            if self._settings.max_retry_timeout is not None:
                stop = stop_any(
                    stop, stop_after_delay(self._settings.max_retry_timeout)
                )
            retrying = AsyncRetrying(
                stop=stop,
                wait=_RetryAfterWait(
                    max_retry_wait=self._settings.max_retry_wait,
                    max_retry_timeout=self._settings.max_retry_timeout,
                ),
                retry=lambda state: self._should_retry(state, retry=retry),
                before_sleep=lambda state: self._latch_backoff(
                    state, self._rate_class(request)
                ),
                reraise=True,
            )
            response = await retrying(
                self._send_once, request, follow_redirects=follow_redirects
            )
        if cache_key_value is not None:
            return await self._cache_update(
                cache_key_value, revalidate, request, response
            )
        return response

    @asynccontextmanager
    async def stream(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | httpx.Timeout | None = None,
        follow_redirects: bool | None = None,
    ) -> AsyncGenerator[httpx.Response]:
        """Open a streaming HTTP response with auth, rate limiting, and error mapping.

        Yields the open :class:`httpx.Response` for incremental consumption (for
        example downloading Zenodo files or large dumps). Calls
        :meth:`_on_response` before raising typed errors on status >= 400, and
        refreshes cached OAuth tokens once on HTTP 401. ``follow_redirects``
        overrides ``settings.follow_redirects`` for this call, as in
        :meth:`request`: when a redirect changes the origin, the next hop
        carries nothing the auth strategy added (headers or query parameters).
        """
        effective_timeout = httpx.USE_CLIENT_DEFAULT if timeout is None else timeout
        for attempt in range(2):
            request = self._http_client.build_request(
                method,
                self._resolve_url(path),
                params=params,
                headers=self._effective_headers(headers),
                timeout=effective_timeout,
            )
            template = self._clone_request(request)
            send = self._send_and_map(
                template,
                streaming=True,
                follow_redirects=follow_redirects,
                timeout=effective_timeout,
                refresh_auth=attempt == 0,
            )
            try:
                async for response, refresh in send:
                    if refresh:
                        break
                    yield response
                    return
            finally:
                await send.aclose()

    @asynccontextmanager
    async def _stream_following(
        self,
        request: httpx.Request,
        template: httpx.Request,
        follow: Any,
        timeout: Any,
    ) -> AsyncGenerator[httpx.Response]:
        """Open ``request`` as a stream, following redirects hop by hop when wanted.

        Redirect hops are closed after :meth:`_redirect_request` rebuilt the
        next request from them, so a cross-origin hop never carries anything
        the auth strategy added. ``template`` is the pre-authentication copy
        of ``request``.
        """
        following = self._wants_following(follow)
        history: list[httpx.Response] = []
        while True:
            response = await self._http_client.send(
                request,
                stream=True,
                follow_redirects=False,
            )
            try:
                redirect = (
                    self._redirect_request(request, template, response)
                    if following and response.has_redirect_location
                    else None
                )
                if redirect is None:
                    response.history = history
                    yield response
                    return
                await response.aread()
            finally:
                await response.aclose()
            history.append(response)
            if len(history) > self._http_client.max_redirects:
                raise httpx.TooManyRedirects(
                    "Exceeded maximum allowed redirects.", request=request
                )
            request = redirect

    async def download(
        self,
        path: str,
        dest: Path | str,
        *,
        headers: Mapping[str, str] | None = None,
        follow_redirects: bool = True,
        checksum: str | None = None,
        checksum_algorithm: str = "md5",
        checksum_error_message: Callable[[str], str] | None = None,
    ) -> Path:
        """Stream a response body to ``dest`` and return the path.

        The body goes to a temporary file next to ``dest`` and replaces
        ``dest`` only after the last chunk arrived. A failed or interrupted
        download leaves an existing file at ``dest`` untouched and no partial
        file behind. Parent directories are created when missing.

        ``follow_redirects`` defaults to ``True``, because file hosts usually
        redirect to storage. Status errors raise as in :meth:`request`. When
        the server announces a ``Content-Length`` and fewer bytes arrive,
        the download raises :class:`NetworkError` and leaves no file: httpx
        does not treat a connection that closes early as an error.

        When ``checksum`` is provided, the digest is computed incrementally
        in the worker thread during chunk writes using ``checksum_algorithm``
        (default ``"md5"``) and verified before replacing ``dest``. A
        mismatch deletes the temporary file and raises :class:`APIError`.
        """
        hasher: Any | None = None
        if checksum is not None:
            algorithm = checksum_algorithm.strip().lower().replace("-", "")
            hasher = hashlib.new(algorithm)
        target = Path(dest)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(f"{target.name}.{uuid4().hex}.part")
        try:
            async with self.stream(
                "GET",
                path,
                headers=headers,
                follow_redirects=follow_redirects,
            ) as response:
                try:
                    await _write_body(response, temp, hasher=hasher)
                except httpx.TimeoutException as error:
                    req = attached_request(response)
                    url_text = self._sanitize_url(req.url if req is not None else path)
                    raise TimeoutError(
                        f"Download timed out: {url_text}",
                        request=req,
                        redacted_query_params=self._redacted_query_params,
                    ) from error
                except httpx.RequestError as error:
                    req = attached_request(response)
                    url_text = self._sanitize_url(req.url if req is not None else path)
                    raise NetworkError(
                        f"Download interrupted while streaming "
                        f"{url_text}: "
                        f"{self._sanitize_url(error)}",
                        request=req,
                        redacted_query_params=self._redacted_query_params,
                    ) from error
                declared = _declared_length(response)
                if declared is not None and temp.stat().st_size != declared:
                    req = attached_request(response)
                    raise NetworkError(
                        f"Download truncated: received {temp.stat().st_size} of "
                        f"{declared} bytes: "
                        f"{self._sanitize_url(req.url if req is not None else path)}",
                        response=response,
                        redacted_query_params=self._redacted_query_params,
                    )
                if hasher is not None and checksum is not None:
                    expected = checksum.strip().lower()
                    digest = hasher.hexdigest()
                    if digest != expected:
                        req = attached_request(response)
                        url_text = self._sanitize_url(
                            req.url if req is not None else path
                        )
                        message = (
                            checksum_error_message(digest)
                            if checksum_error_message is not None
                            else (
                                f"Downloaded {url_text} does not match the declared "
                                f"{checksum_algorithm} {checksum}; the file has "
                                f"{digest}. It was removed."
                            )
                        )
                        raise APIError(
                            message,
                            response=response,
                            redacted_query_params=self._redacted_query_params,
                        )
                temp.replace(target)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
        return target

    async def get_json(
        self,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | httpx.Timeout | None = None,
        retry: bool | None = None,
        follow_redirects: bool | None = None,
    ) -> Any:
        """Send a GET and return the parsed JSON body.

        ``timeout``, ``retry``, and ``follow_redirects`` forward to
        :meth:`request` exactly as documented there.
        """
        response = await self.request(
            "GET",
            path,
            params=params,
            headers=headers,
            timeout=timeout,
            retry=retry,
            follow_redirects=follow_redirects,
        )
        return self._parse_body(response)

    async def _fetch_model[M: BaseModel](
        self,
        model: type[M],
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | httpx.Timeout | None = None,
        retry: bool | None = None,
        follow_redirects: bool | None = None,
    ) -> M:
        """GET ``path``, parse the body, and validate it into ``model``.

        Shortcut for hand-rolled endpoints that fetch one JSON document and
        validate it; the request and response of the call are attached to a
        raised :class:`ValidationError`. ``_parse_body`` decodes the body, so
        an overriding decoder (for example XML) applies here too.
        """
        response = await self.request(
            "GET",
            path,
            params=params,
            headers=headers,
            timeout=timeout,
            retry=retry,
            follow_redirects=follow_redirects,
        )
        return validate_model(
            model,
            self._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def aclose(self) -> None:
        """Close the HTTP client when owned, and the auth strategy's resources.

        Also drops every response and cache-hit listener: a closed client
        sends nothing, so registered listeners have nothing left to observe
        and holding them would leak their closures. A cache the client built
        itself from ``cache_enabled`` is closed too; a cache instance passed
        to the constructor stays owned by the caller.
        """
        try:
            if self._should_close_client and not self._http_client.is_closed:
                await self._http_client.aclose()
        finally:
            await self._auth.async_close()
            self._response_listeners.clear()
            self._cache_hit_listeners.clear()
            if self._owns_cache and isinstance(self._cache, SqliteCache):
                cache = self._cache
                self._cache = None
                await run_in_thread(cache.close)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object | None,
    ) -> None:
        await self.aclose()
