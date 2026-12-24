---
title: Configuration
---

# Configuration

`BaseApiSettings` is a [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
model holding the client's tunables. Subclass it per API, set an `env_prefix`
so that the environment variables cannot collide across libraries, and add
API-specific fields.

```python
from pydantic_settings import SettingsConfigDict

from bibliofabric import BaseApiSettings


class FooSettings(BaseApiSettings):
    model_config = SettingsConfigDict(
        env_prefix="FOO_", env_file=".env", extra="ignore"
    )
```

Every client constructor resolves its settings through one core helper,
`resolve_settings` in `bibliofabric.config`: it takes the settings instance the
caller passed, or builds a default one, applies the constructor's `mailto` and
credential keywords on top, and returns a frozen instance. A keyword that
names no settings field raises `ConfigurationError` instead of being dropped,
so a typo cannot silently change client behavior.

| Field | Default | Meaning |
|---|---|---|
| `timeout` | 30.0 | Request timeout in seconds (`> 0`) |
| `connect_timeout` | None | Optional TCP/TLS connect timeout in seconds (`> 0`); defaults to `timeout` |
| `follow_redirects` | False | Whether owned `httpx` clients follow HTTP 3xx redirects |
| `max_retries` | 3 | Retries per request (`>= 0`) |
| `max_retry_wait` | 60.0 | Upper bound in seconds for the exponential backoff between retries (`>= 0`); a server-sent `Retry-After` is honored even above it |
| `max_requests_per_second` | None | Default-class client-side rate limit (`> 0`); `None` disables it |
| `max_concurrency` | 10 | Shared concurrent requests bound (`> 0`); also auto-sizes connection pools |
| `rate_limits` | `{}` | Optional per-class rates (`dict[str, float \| None]`) used with `BaseApiClient._rate_class()` |
| `shared_pacing` | False | Whether clients of one source with the same credential and pacing settings fall under one limiter, and clients on one origin fall under one gate; see [Throttling](client.md#throttling) |
| `user_agent` | None | Overrides the default User-Agent |
| `mailto` | None | Contact address, added to the User-Agent |

A settings class can set `uniform_pace_clears_rate_limits = True`. On those
clients, setting `max_requests_per_second` without also setting `rate_limits`
clears the per-class map, so the overall pace applies to every request class.

| Field | Default | Meaning |
|---|---|---|
| `max_requests_per_window` | None | Request cap of the `"default"` class per window (`> 0`); set together with `window_seconds` |
| `window_seconds` | None | Length of the `"default"` class window in seconds (`> 0`) |
| `window_limits` | `{}` | Per-class window caps (`dict[str, tuple[int, float]]` of `(max_requests, window_seconds)`) used with `BaseApiClient._rate_class()` |
| `quota_exceeded` | `"wait"` | What a client does when quota headers report the quota exhausted (`"wait"` sleeps to the reset, `"raise"` raises `QuotaExhaustedError`) |
| `max_quota_wait` | 3600.0 | Upper bound on waiting out a quota reset, in seconds (`> 0`) |

| Field | Default | Meaning |
|---|---|---|
| `cache_enabled` | False | Whether successful `GET` responses are served from an HTTP cache (`False` keeps the previous behavior) |
| `cache_ttl` | 604800 | Seconds a cached `GET` response stays fresh (`> 0`); each client's settings class ships a tier default (see [Caching responses](caching.md)) |
| `cache_sqlite_path` | None | File of the SQLite cache used when `cache_enabled` is set; `None` selects the in-memory cache |

A rate class can carry a window cap on top of its per-second pace. A window
is fixed: the first request inside it starts it, and once the class has sent
its cap inside that window, the limiter holds further requests of the class
until the window rolls over. `max_requests_per_window` and `window_seconds`
describe the `"default"` class; `window_limits` sets caps for any class a
client's `_rate_class()` assigns, and an explicit `window_limits["default"]`
entry wins over the scalar pair. The accounting is in-process only. Setting
one of the scalar pair without the other is a validation error.

```python
from bibliofabric.nasads import NasAdsSettings

settings = NasAdsSettings(_env_file=None, api_token=None)
print(settings.window_limits["search"])
```

This prints `(5000, 86400.0)`: NASA ADS caps its `search` class at the
documented 5,000 daily searches through a fixed 24-hour window.

Clients that watch quota headers (declared by the client subclass, for
example NASA ADS and its `X-RateLimit-*` trio) latch an exhausted-quota hold
when a response reports no remaining quota. With the default
`quota_exceeded="wait"`, the next request of that rate class sleeps until
the reset the headers reported; with `"raise"`, it raises
`QuotaExhaustedError` instead. Under both policies the client raises when
the reset is unreported or when the wait would exceed `max_quota_wait`.

When creating an owned `httpx.AsyncClient` / `httpx.Client`, `BaseApiClient`
auto-sizes `httpx.Limits` from `max_concurrency`:
`max_connections=max(20, max_concurrency * 2)` and
`max_keepalive_connections=max(10, max_concurrency)`.

When `user_agent` is not set, the client builds
`<client>/<version> (+<homepage>; mailto:<mailto>)`. `<client>` names the
module that defines the settings class: the core settings name `bibliofabric`,
and a bundled client names its subpackage (for example `bibliofabric.openalex`).
The version and homepage come from the `bibliofabric` distribution.

## API reference

::: bibliofabric.config
