# How the core works

All sixteen clients stand on one core, and this section describes that core.
It is the framework for building asynchronous and synchronous API clients for
scholarly metadata sources: `BaseApiClient` owns the HTTP lifecycle,
`ResourceClient` turns one endpoint into typed calls, and the query dialect,
unwrappers, auth strategies, and settings classes fill in what varies per
API. This section is for you if you build a client on the core for a source
the package doesn't cover yet, or if you want to know what a client inherits.
If you only call the existing clients, the [guide](../guide/index.md) tells
you everything you need.

Built on `httpx` and `pydantic`, the core handles the boilerplate every API
client needs: retries, throttling, authentication, streaming, paging, batch
retrieval, error mapping, and typed resource clients. A client adds only what
is specific to its API. The sixteen clients built on it,
[OpenAlex](../openalex/index.md), [OpenAIRE](../openaire/index.md),
[Crossref](../crossref/index.md), and the thirteen listed in the
[overview](../index.md), each add their subpackage on top.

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

## Where to start

Read [The HTTP client](client.md), [Resources](resources.md), and
[Building a client](writing-a-client.md) first. Together they cover the HTTP
lifecycle, the typed per-endpoint clients, and the full recipe for a new
client. The remaining pages each describe one component: [Sync usage](sync.md)
covers the generated sync twins (`SyncBaseApiClient`, `SyncResourceClient`),
[Paging](paging.md) covers the dialects and `Page`, [Unwrapping](unwrap.md)
covers the response envelope protocol, and [Errors, retries, and
limits](errors.md) covers the failure paths. The reference pages cover
[Configuration](config.md), [Authentication](auth.md), [Identifiers](ids.md),
[Types](types.md), and [Exceptions](exceptions.md).
