---
title: The HTTP client
---

# The HTTP client

`BaseApiClient` owns the HTTP lifecycle for every client in the package: it
builds requests against a base URL, applies an auth strategy, throttles
concurrency and request rate, retries transient failures, supports streaming
downloads, and maps error statuses to the bibliofabric exception hierarchy. It
never parses response models; resource clients do that through a
`ResponseUnwrapper`.

## Requests and errors

`request()` always returns an `httpx.Response` and raises on any status of
400 or higher. A 404 raises `NotFoundError`, a 429 raises `RateLimitError`,
401 and 403 raise `AuthError`, and other statuses raise `APIError`. Network
failures raise `NetworkError`, and timeouts raise `TimeoutError`.

`stream()` is an async context manager on the async client and a sync context
manager on `BaseApiSyncClient`. It yields an open `httpx.Response` for
incremental reads, and it applies auth, rate limiting, `_on_response()`, the
single retry after a 401 token refresh, and typed error mapping.

Override `_on_response(response)` to observe every response before status
errors are raised, for example to record rate-limit headers or timings.

To observe the responses of one client instance without subclassing, call
`client.add_response_listener(listener)`. The listener receives the final
response of every sent request after `_on_response()`, retries and error
responses included; the intermediate hops of a followed redirect chain stay
available through `response.history`. The client reads its quota headers and,
on a streamed response with status 400 or above, the error body before the
listeners run, so `response.content` holds the bytes as received for
non-streamed responses and for streamed errors. A listener exception
propagates as itself and never triggers a retry of the upstream request.
`client.remove_response_listener(listener)` detaches a listener, and
`aclose()` clears the listener list. A caller can use a listener to keep
the raw payloads behind parsed models. The cache-hit listener
(`add_cache_hit_listener`) observes the requests a fresh cache entry
answers; see the caching page for its contract.

The `_default_headers` property, a `Mapping[str, str]` that defaults to `{}`,
adds headers to every `request()` and `stream()` call. Subclasses override
the property to pin one representation for a whole API, for example
`{"Accept": "application/vnd.orcid+json"}` for ORCID or
`{"Accept": "application/ld+json"}` for the ISSN Portal. Per-call `headers=`
entries win, matched case-insensitively. A `User-Agent` pinned in
`_default_headers` also wins over the fallback User-Agent that is injected for
a caller-owned `http_client`.

## Retries

By default (`retry=None`), retries apply to the idempotent methods `GET`,
`HEAD`, `OPTIONS`, `PUT`, and `DELETE`, and they cover 429, 500, 502, 503,
504, network failures, and timeouts, up to `settings.max_retries`. Pass
`retry=True` to enable retries on `POST` and `PATCH`, or `retry=False` to
disable retries for a single call. The wait honors `Retry-After` (seconds or
an HTTP date) exactly, even above `settings.max_retry_wait`; only the
exponential backoff is capped at `settings.max_retry_wait`.

Override `_is_retryable(response)` to veto retries. OpenAlex answers some 429s
with `reason: "daily_budget"` in the error body (exposed as `err.body`), and
a client can refuse to retry exactly those.

## Redirects

Pass `follow_redirects=True`, `False`, or `None` on `request()` and
`stream()`. The default `None` keeps `settings.follow_redirects`. `False`
returns the 3xx response itself so that the caller can read its `Location`
header. `True` follows redirects, including to another host, which is how
content negotiation through doi.org works.

A redirect that changes the origin (scheme, host, or port) never carries
headers or query parameters that the auth strategy added, so credentials do
not cross to another host. Caller-supplied `Authorization` and `Cookie`
headers are dropped on origin changes, as httpx does. Redirects are followed
hop by hop, up to the HTTP client's `max_redirects`, and the HTTP client's
cookie jar fills the `Cookie` header of each hop with the cookies stored for
that host, as httpx's own redirect handling does.

## Downloads

`download(path, dest, *, headers=None, follow_redirects=True)` streams a
response body into a temporary file next to `dest` and moves it over `dest`
after the last chunk arrived. An interrupted download therefore leaves no
partial file, and an existing file stays untouched. Parent directories are
created when missing. The sync twin is `BaseApiSyncClient.download`.

## Throttling

Throttling is configured with `settings.max_requests_per_second`,
`settings.rate_limits`, and `settings.max_concurrency`. A rate class can
also carry a window cap through `settings.window_limits` (or the
`max_requests_per_window` and `window_seconds` pair for the default class):
once the class has sent its cap inside one fixed window, further requests of
the class wait until the window rolls over. Clients that declare quota
headers (NASA ADS, OpenAlex) latch an exhausted-quota hold from the
`X-RateLimit-*` headers of each response and hold that rate class until the
reset, or raise `QuotaExhaustedError` under `quota_exceeded="raise"` or when
the wait exceeds `max_quota_wait`. Owned `httpx` clients
also auto-size `httpx.Limits` from `max_concurrency` and honor
`follow_redirects` and `connect_timeout`.

## Caching

With `cache_enabled` (or a `cache` constructor argument) the client stores
successful `GET` responses and serves them again until their TTL expires,
revalidating stale entries with `ETag` / `Last-Modified` when the server
supports it. The how-to is in [Caching responses](caching.md).

## Secrets

Debug logs and exception strings redact built-in secret patterns plus any
`redacted_query_params` and `redacted_headers` declared by the auth strategy.

## Caller-owned HTTP clients

A caller-owned `http_client` passed to the constructor is not closed by
`aclose()`.

## API reference

::: bibliofabric.BaseApiClient
