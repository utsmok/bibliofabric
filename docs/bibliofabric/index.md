# Core

The core of `bibliofabric` is a framework for building asynchronous and
synchronous API clients for scholarly and bibliometric data sources. The
sixteen clients in this package ([OpenAlex](../openalex/index.md),
[OpenAIRE](../openaire/index.md), [Crossref](../crossref/index.md), and
thirteen more listed in the [overview](../index.md)) are built on it.

Built on `httpx` and `pydantic`, the core handles the boilerplate every API
client needs: retries, throttling, authentication, streaming, paging, batch
retrieval, error mapping, and typed resource clients. A client adds only what
is specific to its API.

## Who is this for?

Use a client when your source is covered; the [overview](../index.md) lists
all of them. Read the core pages when you build a client for a source that is
not covered yet, or when you want to know what a client inherits.

## Core concepts

| Component | Role |
|---|---|
| `BaseApiClient` / `SyncBaseApiClient` | Generic async/sync HTTP client: idempotent retries, throttling, auth, `on_response()`, `stream()`, error mapping |
| `QueryDialect` | Declares an API's paging, offset limits, sort, search, and select parameters |
| `ResourceClient[E]` / `SyncResourceClient[E]` | Typed client for one endpoint: get, exists, search, iterate, count, batch_get |
| `Page[E]` | Uniform search result envelope |
| `ResponseUnwrapper` | Protocol for parsing API-specific JSON envelopes |
| `AuthStrategy` | Pluggable auth: bearer, HTTP Basic, query parameter, header, OAuth2 client-credentials & refresh-token |
| `BaseApiSettings` | pydantic-settings configuration with env var support |

Start with the [quick start](client.md), then read:

- [Client](client.md) — HTTP lifecycle, retries, streaming, throttling
- [Sync usage](sync.md) — generated sync twins (`SyncBaseApiClient`, `SyncResourceClient`)
- [Resources](resources.md) — `ResourceClient` and its hooks
- [Paging](paging.md) — dialects and `Page`
- [Unwrapping](unwrap.md) — the response envelope protocol
- [Errors, retries, limits](errors.md)
- [Configuration](config.md), [Authentication](auth.md),
  [Identifiers](ids.md), [Types](types.md), [Exceptions](exceptions.md)
- [Writing a client with sync support](authoring-sync.md)
