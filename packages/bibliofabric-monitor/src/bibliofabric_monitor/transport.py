"""Recording HTTP transport: pacing, retry, evidence capture, and credentials.

The runner gives each API one :class:`RecordingClient`. Every request is
paced to at least ``min_interval`` seconds within that API, logged as one
row for ``requests.jsonl``, and its body is stored as ``raw/<sha256>.gz``.
"""

import asyncio
import email.utils
import gzip
import hashlib
import json
import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from bibliofabric_monitor.redact import (
    redact_headers,
    redact_params,
    redact_text,
    redact_url,
)
from bibliofabric_monitor.spec import Req

#: One bare retry for 429 and 5xx responses, honoring Retry-After up to this
#: many seconds; anything longer is inconclusive rather than a long wait.
RETRY_AFTER_CAP = 60.0

#: Sleep between retries of a transient transport error, in seconds; the
#: second attempt waits twice as long.
TRANSPORT_BACKOFF_SECONDS = 2.0

RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})

#: Raw ASCII control characters that may appear illegally inside JSON strings.
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")

Sink = Callable[[dict[str, Any]], None]


#: Environment variable names the runner reads into the credentials
#: mapping on top of the ``.env`` file, so CI can inject secrets as env
#: vars without a file. The guard scans the run for every value read
#: here, so the pattern covers every credential field of the bibliofabric
#: settings (``DOAB_APIKEY``, ``MIRABEL_PARTNER_KEY``,
#: ``CROSSREF_PLUS_TOKEN``, ``OPENAIRE_REFRESH_TOKEN``, ``PUBMED_EMAIL``).
#: ``*_MAILTO`` names feed the User-Agent, not auth.
_ENV_CREDENTIAL_RE = re.compile(
    r"^(?:MONITOR_[A-Z0-9_]+|MAILTO|[A-Z0-9_]+_(?:APIKEY|KEY|TOKEN|CLIENT_ID|"
    r"CLIENT_SECRET|COOKIE|MAILTO|EMAIL))$"
)


def load_credentials(path: Path) -> dict[str, str]:
    """Parse a ``.env`` file into a mapping, merged with matching env vars.

    Real environment variables override file values, the same precedence
    pydantic-settings uses. Values stay out when missing or empty.
    """
    credentials: dict[str, str] = {}
    if path.is_file():
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, _, value = line.partition("=")
            value = value.strip().strip("'\"")
            if value:
                credentials[name.strip()] = value
    credentials.update(
        {
            name: value
            for name, value in sorted(os.environ.items())
            if value and _ENV_CREDENTIAL_RE.match(name)
        }
    )
    return credentials


def _now_utc() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


_UNSET = object()


@dataclass
class RecordedResponse:
    """One recorded response with its evidence."""

    status_code: int
    headers: dict[str, str]
    body: bytes
    elapsed_ms: int
    sha256: str
    method: str
    url: str
    excerpt: str | None
    _json_cache: Any = field(default=_UNSET, init=False, repr=False)
    json_repaired: bool = field(default=False, init=False)

    def text(self) -> str:
        """Return the body decoded with replacement characters."""
        return self.body.decode("utf-8", "replace")

    def head(self, max_bytes: int = 2048) -> str:
        """Return at most ``max_bytes`` of the body decoded with replacement."""
        return self.body[:max_bytes].decode("utf-8", "replace")

    def json(self) -> Any:
        """Parse the body as JSON, raising ValueError when it is not JSON.

        Raw control characters inside JSON strings are technically illegal
        but occur in real responses; after the strict parse fails, they are
        stripped and the body parsed again. A body that still fails both
        parses raises ValueError. When the second parse succeeds,
        ``json_repaired`` is True.
        """
        if self._json_cache is _UNSET:
            try:
                self._json_cache = json.loads(self.body)
            except ValueError:
                stripped = _CONTROL_CHARACTERS.sub("", self.text())
                self._json_cache = json.loads(stripped)
                self.json_repaired = True
        return self._json_cache


@dataclass
class TransportOutcome:
    """The response of a request, or the transport problem that stopped it."""

    response: RecordedResponse | None = None
    problem: str | None = None


def _headers_dict(headers: httpx.Headers) -> dict[str, str]:
    result: dict[str, str] = {}
    for name, value in headers.multi_items():
        lowered = name.lower()
        if lowered in result:
            result[lowered] = f"{result[lowered]}, {value}"
        else:
            result[lowered] = value
    return result


def _retry_after_seconds(headers: dict[str, str]) -> float | None:
    value = headers.get("retry-after")
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        pass
    # Proxies can merge repeated numeric headers into "60, 60"; the
    # first token carries the intended delay. An HTTP date keeps its
    # comma, so only a numeric first token counts.
    if "," in value:
        token = value.split(",", 1)[0].strip()
        try:
            return float(token)
        except ValueError:
            pass
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except ValueError:
        return None
    if parsed is None or parsed.tzinfo is None:
        return None
    return max(0.0, parsed.timestamp() - time.time())


#: Number of bare attempts per request: the first try plus one retry.
MAX_ATTEMPTS = 2

#: Default per-API HTTP request budget cap enforced by ``Runner``.
DEFAULT_MAX_REQUESTS_PER_API = 100


class RecordingClient:
    """An httpx-backed client that paces, records, and stores every request."""

    def __init__(
        self,
        *,
        api: str,
        min_interval: float,
        raw_dir: Path,
        sink: Sink,
        user_agent: str,
        license_allows_excerpt: bool = False,
        follow_redirects: bool = False,
        timeout: float = 60.0,
        max_requests_per_api: int | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        if max_requests_per_api is not None and max_requests_per_api < 0:
            raise ValueError("max_requests_per_api must be non-negative")
        self.api = api
        self._min_interval = min_interval
        self._raw_dir = raw_dir
        self._sink = sink
        self._user_agent = user_agent
        self._license_allows_excerpt = license_allows_excerpt
        self._max_requests_per_api = max_requests_per_api
        self._http = (
            http_client
            if http_client is not None
            else httpx.AsyncClient(timeout=timeout, follow_redirects=follow_redirects)
        )
        self._last_sent = 0.0
        self.sent_count = 0

    async def aclose(self) -> None:
        """Close the underlying HTTP client."""
        await self._http.aclose()

    async def _pace(self) -> None:
        now = time.monotonic()
        wait = self._last_sent + self._min_interval - now
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_sent = time.monotonic()

    async def send(self, ref: str, req: Req) -> TransportOutcome:
        """Send one request, retrying transient failures, and record it.

        A 429 or 5xx response and a transport error such as ConnectError
        each get one bounded retry with backoff; both attempts are logged.
        """
        headers = {"User-Agent": self._user_agent, **req.headers}
        problem: str | None = None
        response: RecordedResponse | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if (
                self._max_requests_per_api is not None
                and self.sent_count >= self._max_requests_per_api
            ):
                budget_problem = (
                    f"request_budget_exceeded_{self.sent_count}"
                    f"_of_{self._max_requests_per_api}"
                )
                self._sink(
                    self._row(
                        ref,
                        req,
                        headers,
                        attempt,
                        None,
                        {},
                        None,
                        None,
                        0,
                        problem=budget_problem,
                    )
                )
                return TransportOutcome(problem=budget_problem)
            await self._pace()
            outcome = await self._attempt(ref, req, headers, attempt)
            if outcome.problem is not None:
                if attempt < MAX_ATTEMPTS and outcome.problem.startswith(
                    "transport_error_"
                ):
                    await asyncio.sleep(TRANSPORT_BACKOFF_SECONDS * attempt)
                    continue
                return TransportOutcome(problem=outcome.problem)
            response = outcome.response
            assert response is not None
            if response.status_code not in RETRYABLE_STATUSES:
                return TransportOutcome(response=response)
            if attempt == MAX_ATTEMPTS:
                problem = f"status_{response.status_code}_after_retry"
                break
            delay = _retry_after_seconds(response.headers)
            if delay is None:
                delay = 2.0
            if delay > RETRY_AFTER_CAP:
                return TransportOutcome(
                    response=response,
                    problem=f"retry_after_{delay:.0f}s_over_{RETRY_AFTER_CAP:.0f}s_cap",
                )
            await asyncio.sleep(delay)
        return TransportOutcome(response=response, problem=problem)

    async def _attempt(
        self, ref: str, req: Req, headers: dict[str, str], attempt: int
    ) -> TransportOutcome:
        self.sent_count += 1
        started = time.monotonic()
        status: int | None = None
        response_headers: dict[str, str] = {}
        body = b""
        sha256: str | None = None
        try:
            response = await self._http.request(
                req.method,
                req.url,
                params=req.params or None,
                headers=headers,
                json=req.json,
                data=dict(req.data) if req.data else None,
            )
            body = await response.aread()
            status = response.status_code
            response_headers = _headers_dict(response.headers)
        except httpx.HTTPError as error:
            elapsed_ms = int((time.monotonic() - started) * 1000)
            self._sink(
                self._row(
                    ref,
                    req,
                    headers,
                    attempt,
                    None,
                    {},
                    None,
                    None,
                    elapsed_ms,
                    problem=type(error).__name__,
                )
            )
            return TransportOutcome(problem=f"transport_error_{type(error).__name__}")
        elapsed_ms = int((time.monotonic() - started) * 1000)
        sha256 = hashlib.sha256(body).hexdigest()
        self._store_body(sha256, body)
        excerpt = None
        if self._license_allows_excerpt and body:
            excerpt = redact_text(body[:500].decode("utf-8", "replace"))
        recorded = RecordedResponse(
            status_code=status if status is not None else 0,
            headers=response_headers,
            body=body,
            elapsed_ms=elapsed_ms,
            sha256=sha256,
            method=req.method,
            url=redact_url(req.url),
            excerpt=excerpt,
        )
        self._sink(
            self._row(
                ref,
                req,
                headers,
                attempt,
                status,
                redact_headers(response_headers),
                sha256,
                len(body),
                elapsed_ms,
                excerpt=excerpt,
            )
        )
        return TransportOutcome(response=recorded)

    def _store_body(self, sha256: str, body: bytes) -> None:
        if not self._license_allows_excerpt:
            return
        self._raw_dir.mkdir(parents=True, exist_ok=True)
        target = self._raw_dir / f"{sha256}.gz"
        if target.exists():
            return
        target.write_bytes(gzip.compress(body))

    def _row(
        self,
        ref: str,
        req: Req,
        req_headers: dict[str, str],
        attempt: int,
        status: int | None,
        response_headers: dict[str, str],
        sha256: str | None,
        size: int | None,
        elapsed_ms: int,
        excerpt: str | None = None,
        problem: str | None = None,
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "ts": _now_utc(),
            "api": self.api,
            "ref": ref,
            "attempt": attempt,
            "method": req.method,
            "url": redact_url(req.url),
            "params": redact_params(req.params),
            "request_headers": redact_headers(req_headers),
            "status": status,
            "response_headers": response_headers,
            "sha256": sha256,
            "size": size,
            "elapsed_ms": elapsed_ms,
        }
        if excerpt is not None:
            row["excerpt"] = excerpt
        if problem is not None:
            row["problem"] = problem
        return row
