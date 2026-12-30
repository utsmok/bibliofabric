---
title: Errors, retries, and limits
---

# Errors, retries, and limits

## Status mapping

`request()` and `stream()` raise on any status >= 400:

| Status | Exception |
|---|---|
| 404 | `NotFoundError` |
| 429 | `RateLimitError` (carries `retry_after` when sent) |
| 401, 403 | `AuthError` (carries `body` when JSON) |
| others | `APIError` |

Network failures raise `NetworkError`; timeouts raise `TimeoutError` (also a
builtin `TimeoutError`). Every exception exposes `.status_code`, `.request`,
and `.response` when available. `bibliofabric.attached_request(response)`
gives you the request that produced a response for your own
`validate_model()` calls, returning `None` instead of raising when the
response is detached (hand-built or mocked). `APIError` and `AuthError` expose
`.body` with
the parsed JSON error payload and include a concise, sanitized summary of the
upstream body in `str(err)`, so callers see details like OpenAlex's
`reason=daily_budget` immediately. Custom credential query parameters declared
by an auth strategy (`redacted_query_params`) are scrubbed from both logs and
exception strings.

## The exception hierarchy

All exceptions derive from `BibliofabricError`:

```
BibliofabricError
├── ConfigurationError
├── AuthError                 # 401/403, token fetch failure
├── NetworkError              # DNS failure, connection refused
├── TimeoutError              # also a builtin TimeoutError
├── ValidationError           # response record failed pydantic validation
├── QuotaExhaustedError       # client refused to send: quota exhausted
└── APIError                  # other error statuses
    ├── NotFoundError         # 404
    │   └── WithheldError     # source holds the record but refuses to serve
    │                         # this representation; subclasses NotFoundError
    ├── RateLimitError        # 429
    ├── BlockedError         # bot challenge instead of data
    └── OaiRequestError       # OAI-PMH error element, carries .code
        └── BadResumptionTokenError  # badResumptionToken: restartable
```

Import every exception from the package root. `APIError` and its subclasses
also carry `body`, the parsed JSON error payload (or `None`), so callers can
read fields like OpenAlex's `reason`. The OAI-PMH harvester maps the
`error` element of an answer onto this hierarchy; the full mapping is in
[The OAI-PMH harvester](oai.md).

## Refusals that look like misses

Two errors mean that the record exists and this client did not get it.
Catch them apart from a real miss when the two must lead to different next
steps.

- `WithheldError`, a `NotFoundError` subclass: the source answered a wrapper
  that says the record is withheld from this route. Europe PMC does so with
  an `isOpenAccess="N"` wrapper on its full-text routes.
- `BlockedError`, an `APIError` subclass: the answer was a bot challenge. On
  HTTP 200 the body decoders raise it in place of the invalid-JSON error, for
  a challenge page or for the empty HTTP 202 that AWS WAF sends when its
  challenge is armed (Harvard Dataverse does this). A 403 or 405 that carries
  a challenge page or the `x-amzn-waf-action` header raises it instead of
  `AuthError` or a plain `APIError`. The client does not retry a blocked
  answer.

Count both as a failed ask and never as an absence.

## Retries

By default (`retry=None`), automatic retries apply to idempotent HTTP methods
(`GET`, `HEAD`, `OPTIONS`, `PUT`, `DELETE`) and cover 429, 500, 502, 503, 504,
network failures, and timeouts, up to `settings.max_retries` (default 3,
meaning four attempts). Non-idempotent methods (`POST`, `PATCH`) are not
retried automatically unless the caller passes `retry=True` (for example on
read-only `POST` batch endpoints). Pass `retry=False` to disable retries for a
single call.

When the server sends `Retry-After` (seconds or HTTP date), the wait
honors it exactly, even above `settings.max_retry_wait`; only the
jittered exponential backoff is capped at `settings.max_retry_wait`.

For auth strategies that expose `invalidate_token()` (`ClientCredentialsAuth`,
`RefreshTokenAuth`), HTTP 401 triggers one automatic token invalidation and
retry before raising `AuthError`.

To veto retries, override `_is_retryable(response)` on the client. A non-
retryable 429 surfaces immediately as `RateLimitError`:

```python
import httpx

from bibliofabric import BaseApiClient


class FooClient(BaseApiClient):
    def _is_retryable(self, response: httpx.Response) -> bool:
        if response.status_code == 429:
            try:
                body = response.json()
            except ValueError:
                body = None
            if isinstance(body, dict) and body.get("reason") == "daily_budget":
                return False
        return super()._is_retryable(response)
```

Override `_on_response(response)` to inspect every HTTP response (including
rate-limit headers or timings) before error statuses are raised.

## Limits

Three settings throttle the client: `max_requests_per_second` sets the
`"default"` rate class, `rate_limits` adds per-class rates (routed via
`_rate_class(request)`), and `max_concurrency` bounds requests in flight
(default 10) and sizes the owned `httpx` connection pool. Set a class rate to
`None` to disable spacing for that class. The limiter reserves each caller's
pacing slot and sleeps before acquiring a concurrency slot, so waiting callers
of one class never starve another class.

## Malformed pages

A page whose envelope key is missing or not a list (for example a body
without `results`, `data`, `hits.hits`, or `member`) is a malformed or
throttled answer, not an empty page. The unwrappers raise `APIError` for
such a body instead of reading it as zero records, so `search()`,
`iterate()`, and `batch_get()` fail loudly rather than silently stopping.
An HTML body, truncated JSON, or any other unparseable answer raises
`APIError` the same way. Two shapes still read as empty because upstream
sends them for legitimate empty results: OAI-PMH feeds without entries,
and JSON:API routes that answer a single object in `data` instead of a
list (for example an OSF preprint storage root).

When an answer carries `Retry-After`, the client also defers that rate
class for the stated cooldown after a 429 or 503, so requests for the
same class wait instead of burning retries. Set
`settings.shared_pacing = True` when several clients of the same source
live in one process; they then share one pacing state per source,
credential, and pacing settings, and one shared cooldown.

## Configuration and validation failures

Passing unsupported search parameters (`query`, `select`, `sort`, `cursor`, or
`page`) for a resource's `QueryDialect`, or exceeding `QueryDialect.max_offset`,
raises `ConfigurationError` immediately before any HTTP request is sent.

Records that fail pydantic validation raise `ValidationError` carrying the
rejected payload in `raw` (use `bibliofabric.validate_model()` on custom
endpoints for the same wrapping). `get()` raises the same `ValidationError`
with the request and response attached when the unwrapped item contains none
of the keys the model declares. `search()`, `batch_get()`, `iterate()`,
`collect()`, and `first()` can tolerate bad records with
`on_error="skip", failures=my_list`; each skipped record appends its
`ValidationError`, which carries the untouched payload in `.raw`, to the list.

Error strings redact credential query parameters such as `api_key` and token
values from URLs.

## API reference

::: bibliofabric.exceptions
