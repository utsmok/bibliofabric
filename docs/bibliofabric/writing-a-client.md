---
title: Building a client
---

# Building a client on `bibliofabric`

This guide walks through adding a new client to `bibliofabric`: the subpackage
layout, settings, authentication, paging, unwrapping, resource hooks,
sync-twin generation, tests, and the registration steps.

For the rules governing generated synchronous twins (`_sync/`), see
[Writing a client with sync support](authoring-sync.md); this page focuses on
the full client architecture and the `bibliofabric` API surface.

## Conventions every client follows

These conventions apply to every client, existing and new. When you add a
route, name it so that it fits the vocabulary below instead of inventing a
second vocabulary.

### Naming

The object a user constructs is `<Source>Client`, for example
`OpenAlexClient`. Every object a user reaches through a client attribute is
a `<Concept>Resource` with no source prefix, for example `WorksResource` on
`client.works`. The core base class is `Resource`. A client with shared
behavior keeps a client-scoped base named `<Source>Resource`, for example
`CrossrefResource`, next to the client's `_async/` modules, and does not
export that base. Helper clients that are not resources stay private with a
leading underscore, like Wikidata's `_WikidataQueryClient`.

Sync twins rename by suffix only: `OpenAlexClient` becomes
`OpenAlexSyncClient`, `WorksResource` becomes `WorksSyncResource`, and
`BaseApiClient` becomes `BaseApiSyncClient`. `scripts/unasync.py` derives
these names, and `tests/test_public_exports.py` accepts only this spelling.
Classes that fit neither pattern stay private.

### Method and parameter vocabulary

No client has a resource attribute named `search`. Search verbs live on the
noun resource whose records they find: `client.works.search(...)`,
`client.entities.search(...)`, `client.records.search(...)`.

The method names on a resource mean fixed things:

| Method | Returns | Meaning |
|---|---|---|
| `get(id)` | the record | exactly one record; an unknown id raises `NotFoundError` |
| `exists(id)` | `bool` | the cheapest probe for one id |
| `search(...)` | `Page[E]` | one page of matches |
| `iterate(...)` | async or sync iterator | all pages; `limit` caps the total |
| `collect(...)` | `list[E]` | `iterate()` materialized |
| `first(...)` | record or `None` | the first match, or `None` when nothing matches |
| `count(...)` | `int` | the total; raises `ConfigurationError` when the API reports no total |
| `batch_get(ids)` | `dict[str, E]` | keyed by normalized id; missing ids are absent |

A lookup by an alternate key that can return several records is
`by_<key>(...)` and returns a list, like `by_doi` on the bioRxiv and medRxiv
`details` resource. No method is named after a Python builtin, and no
method that is not "get one record" carries a `get_` prefix. A route an API
does not support on a resource stays as an `unsupported_operation(name,
use=...)` stub typed `NoReturn`.

Parameters use shared names: `filters` first, `query` for free text, `sort`
taking `"field"` or `"field:asc|desc"`, `select` for field projection,
`page` and `page_size` and `offset` for position paging, `cursor` for
cursor paging, `limit` only as a total cap on `iterate` and `collect`,
`on_error` and `failures` for error handling, and `params` for raw query
parameters. The primary id is `id`; an anchor id from another entity is
`<entity>_id`, like `work_id`. Names that collide with builtins change:
`type` becomes `entity_type`, `format` becomes `output_format`, `filter`
becomes `filters`, and `sample` takes `sample_size`. Inputs take
`Sequence[str]`, not `list[str]`.

### Results, exports, and privacy

One page of results is a `Page[E]`. A custom envelope survives only when
the protocol needs request state back, such as Zenodo's OAI resumption
tokens.

Each client subpackage's `__all__` lists the client and its sync twin, the
settings class, the resource classes and their sync twins, filter models,
the record models users receive, and domain helpers a user calls. It does
not re-export core exceptions, `Page`, unwrappers, dialect objects, or
client-scoped resource bases. The root `bibliofabric` package exports the
core: client bases, `Resource` and `SyncResource`, `Page`, `QueryDialect`,
the exceptions, auth strategies, `SafeStr`, `SafeList`, `SafeInt`, the
`normalize_*` helpers, `is_doi`, `is_lei`, `is_raid`, and `unsupported_operation`.

Hooks and plumbing stay private. On `Resource` the hooks include
`_build_filter_params`, `_format_sort`, `_build_batch_params`,
`_default_params`, `_search_path`, `_build_search_body`, `_search_request`,
`_next_cursor`, `_normalize_id`, `_record_keys`, `_item_path`, and the
`_unwrapper` property. On the client they include
`_rate_class`, `_on_response`, `_is_retryable`, `_default_headers`, and
`_unwrapper`, with the constructor keyword `unwrapper=` staying public.
Client-specific helpers follow the same split: private like
`CrossrefClient._last_pool`, or a small public read-only property like
`last_rate_limit_headers` on the OpenAlex and Crossref clients. Public on
clients are `request`, `stream`, `download`, `get_json`, the context
managers, `settings`, `base_url`, the resource attributes, and real user
methods such as `rate_limit()` and `autocomplete()`. Resources keep
`dialect` as their class attribute name.

A search endpoint that reads JSON bodies sets `search_method = "POST"` on
the resource and overrides `_build_search_body(query_params)` to shape the
body. The hook receives what a GET search would send as the query string;
the default returns it unchanged, so only override it when the API nests or
renames keys.

An API that pages through the RFC 5988 `Link` header overrides
`_next_cursor(response, body)` to return
`parse_link_header(response.headers.get("link")).get("next")`, and walks a
route outside `search()` with `_walk_pages`, passing the next URL back to
`fetch_page` as the cursor.

### Models and construction

Models use snake_case fields with the wire name as a pydantic alias and
`populate_by_name=True`. Convenience accessors are plain properties. ISO
dates become `datetime` or `date` objects, and Y/N flags become `bool`.
A raw `dict[str, Any]` field gains a small typed model once its shape is
stable.

A client constructs as `XClient(settings=None, *, base_url=None,
http_client=None, mailto=None, <credentials...>, auth_strategy=None)`,
where the credentials and `auth_strategy` appear only when the API has
auth. The constructor resolves the settings with the core helper
`resolve_settings`, and the resulting settings object is frozen.

## 1. Client layout

A client is a subpackage of `bibliofabric` named after its source, for example
`example` for the Example API. Keep pure code (settings, dialect, unwrapper,
models, identifier helpers) at the subpackage root and put every I/O module
under `_async/`. Never hand-edit `_sync/`; `scripts/unasync.py` generates it
from `_async/`.

```text
packages/bibliofabric/
  src/bibliofabric/example/
    __init__.py          # re-exports async + generated sync names
    config.py            # BaseApiSettings subclass
    dialect.py           # QueryDialect instance(s)
    unwrapper.py         # ResponseUnwrapper implementation
    models/              # Pydantic models (pure)
    _async/
      __init__.py
      client.py          # BaseApiClient subclass
      resources.py       # Resource[E] subclasses (or resources/*.py)
    _sync/               # GENERATED by scripts/unasync.py
  tests/example/
    _async/              # pytest-httpx tests (source of truth)
    _sync/               # GENERATED by scripts/unasync.py
```

See [Writing a client with sync support](authoring-sync.md) for `_concurrency`
primitives (`sleep`, `Lock`, `Limiter`, `run_bounded`, `maybe_await`) and the
naming conventions (`FooClient` → `FooSyncClient`, `WorksResource` →
`WorksSyncResource`). `py.typed` ships once with the distribution.

## 2. Configuration (`BaseApiSettings`)

Subclass `BaseApiSettings` with a unique `env_prefix` so that environment
variables never collide across clients. The client constructor resolves the
settings with the core helper `resolve_settings`:

```python
from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric import BaseApiSettings


class ExampleSettings(BaseApiSettings):
    model_config = SettingsConfigDict(
        env_prefix="EXAMPLE_", env_file=".env", extra="ignore"
    )

    api_key: str | None = None
    timeout: float = Field(default=30.0, gt=0)
    connect_timeout: float | None = Field(default=10.0, gt=0)
    follow_redirects: bool = False
    max_requests_per_second: float | None = Field(default=5.0, gt=0)
    rate_limits: dict[str, float | None] = Field(
        default_factory=lambda: {"search": 2.0, "single": 10.0}
    )
```

Inherited behaviors worth knowing:

- `follow_redirects` (default `False`) and `connect_timeout` (default `None`,
  falling back to `timeout`) apply automatically when `BaseApiClient` creates
  an owned `httpx` client.
- `httpx.Limits` auto-size from `max_concurrency`
  (`max_connections=max(20, max_concurrency * 2)`,
  `max_keepalive_connections=max(10, max_concurrency)`).
- `rate_limits` pairs with `BaseApiClient._rate_class(request)` for per-endpoint
  pacing under a shared concurrency bound; setting a class to `None` disables
  pacing for that class.
- `effective_user_agent()` builds `<package>/<version> (+<homepage>;
  mailto:<mailto>)` automatically from your package metadata when `user_agent`
  is unset.

## 3. Authentication (`AuthStrategy`)

Pick one of the built-in strategies (each implements both `async_authenticate` /
`async_close` and sync `authenticate` / `close`):

| Strategy | When to use |
|---|---|
| `NoAuth()` | Public APIs (default) |
| `HeaderAuth(name, value)` | Static credential headers (e.g. `x-api-key`, `crossref-api-key`, `Client-Id`) |
| `QueryParameterAuth(key_name, key_value)` | Credential query parameters (e.g. `api_key`, `email`) |
| `StaticTokenAuth(token)` | Pre-issued `Authorization: Bearer <token>` |
| `BasicAuth(username, password)` | HTTP Basic (`Authorization: Basic <b64>`, e.g. DataCite Member writes) |
| `ClientCredentialsAuth(client_id, client_secret, token_url, *, scope=None, token_auth_method="basic", ...)` | OAuth2 client-credentials flow with monotonic expiry cache; pass `token_auth_method="post"` when the token endpoint expects form-body credentials (e.g. ORCID) |
| `RefreshTokenAuth(token_url, refresh_token, *, client_id=None, client_secret=None, scope=None, ...)` | OAuth2 refresh-token flow with automatic refresh-token rotation |

### Automatic 401 refresh and secret redaction

Any strategy implementing `invalidate_token() -> None` (including
`ClientCredentialsAuth` and `RefreshTokenAuth`) triggers automatic token
invalidation and a single retry on HTTP 401 inside both `request()` and
`stream()`.

If you write a custom `AuthStrategy`, declare
`redacted_query_params: frozenset[str]` and/or `redacted_headers:
frozenset[str]` (lowercase header names). `BaseApiClient` scrubs those values
from debug logs and all `BibliofabricError` strings automatically.

## 4. Query dialect (`QueryDialect`)

Declare paging, sorting, search, and field-selection rules once in a frozen
`QueryDialect`:

```python
from bibliofabric import QueryDialect

DIALECT = QueryDialect(
    page_size_param="per_page",  # None for unpaged APIs (e.g. OpenCitations)
    max_page_size=200,
    default_page_size=25,
    iterate_page_size=200,  # optional larger page size for iterate()
    count_page_size=0,  # 0 when the API supports zero-row count queries
    page_param="page",  # None if page numbers are unsupported
    page_start=1,  # 0 for zero-based APIs
    offset_param=None,  # e.g. "offset" or "start"; replaces page_param
    max_offset=10_000,  # optional hard cap; raises ConfigurationError if exceeded
    min_page_size=1,  # smaller requested page sizes clamp up to this floor
    cursor_param="cursor",  # takes precedence over page/offset in iterate()
    cursor_start="*",  # set None if the first request omits the cursor param
    cursor_header=None,  # sends the cursor as a request header, e.g. "X-Cursor"
    next_cursor_header=None,  # response header carrying the next cursor
    bool_param_style="true_false",  # "one_zero" for APIs that read booleans as 1/0
    sort_param="sort",
    query_param="q",
    select_param="select",
)
```

Several `QueryDialect` details are worth knowing. `page_size_param=None`
omits the page-size parameter altogether, which fits unpaged endpoints like
OpenCitations or fixed-page-size APIs like ROR v2; `first()` drops
`page_size` on such dialects and reads the first record of the natural
page. `cursor_start=None` sends
the initial cursor request without the cursor parameter; token-based APIs
such as Semantic Scholar bulk search or ClinicalTrials.gov `pageToken` need
it. `max_offset` guards page and offset paging before sending a request,
raising `ConfigurationError` instead of triggering an upstream 400 or 500.
`count_page_size` controls what `count()` requests; the default is `1`, and
`0` fits APIs that return totals with zero rows. When one endpoint differs
from the rest of the API, pass `dialect=...` to `Resource(...)`, for
example Zenodo's 25 unauth versus 100 auth `max_page_size`, or Semantic
Scholar's bulk versus standard search.

## 5. Response unwrapper (`ResponseUnwrapper`)

Implement the 5-method `ResponseUnwrapper` protocol to teach `bibliofabric` how
to read your API's JSON envelope:

```python
from typing import Any


class ExampleUnwrapper:
    def results(self, body: Any) -> list[dict[str, Any]]:
        return list(body.get("results", []))

    def item(self, body: Any) -> dict[str, Any]:
        return dict(body)

    def total(self, body: Any) -> int | None:
        meta = body.get("meta")
        return meta.get("count") if isinstance(meta, dict) else None

    def next_cursor(self, body: Any) -> str | None:
        meta = body.get("meta")
        return meta.get("next_cursor") if isinstance(meta, dict) else None

    def meta(self, body: Any) -> dict[str, Any]:
        return {k: v for k, v in body.items() if k != "results"}
```

For JSON:API envelopes (DataCite's shape), you do not need a custom unwrapper.
`JsonApiUnwrapper` from `bibliofabric.unwrap` implements the protocol with
`cursor_param="page[cursor]"`; see [Unwrapping responses](unwrap.md).

## 6. API client (`_async/client.py`)

Subclass `BaseApiClient` to wire `base_url`, `settings`, `unwrapper`, `auth`,
resource attributes, and optional HTTP lifecycle hooks:

```python
import httpx

from bibliofabric import AuthStrategy, BaseApiClient, HeaderAuth, NoAuth
from bibliofabric.config import resolve_settings

from ..config import ExampleSettings
from ..unwrap import ExampleUnwrapper
from .resources import WorksResource


class ExampleClient(BaseApiClient):
    def __init__(
        self,
        settings: ExampleSettings | None = None,
        *,
        base_url: str | None = None,
        mailto: str | None = None,
        auth_strategy: AuthStrategy | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        resolved = resolve_settings(settings, ExampleSettings, mailto=mailto)
        effective_auth = auth_strategy
        if effective_auth is None:
            effective_auth = (
                HeaderAuth("x-api-key", resolved.api_key)
                if resolved.api_key
                else NoAuth()
            )
        super().__init__(
            base_url=base_url or "https://api.example.org/v1",
            settings=resolved,
            unwrapper=ExampleUnwrapper(),
            auth=effective_auth,
            http_client=http_client,
        )
        self.last_credits_used: str | None = None
        self.works = WorksResource(self)

    def _rate_class(self, request: httpx.Request) -> str:
        return "search" if request.url.path.endswith("/works") else "single"

    def _on_response(self, response: httpx.Response) -> None:
        # Invoked after every HTTP response, before status errors raise.
        self.last_credits_used = response.headers.get("X-RateLimit-Credits-Used")

    def _is_retryable(self, response: httpx.Response) -> bool:
        # Veto retries for non-transient 429s (e.g. exhausted daily budget).
        if response.status_code == 429:
            try:
                if response.json().get("reason") == "daily_budget":
                    return False
            except ValueError:
                pass
        return super()._is_retryable(response)
```

Several `BaseApiClient` capabilities matter for custom endpoints. Override
the `_default_headers` property (a `Mapping[str, str]`, default `{}`) to pin
one representation for a whole API. These headers go out with every
`request()` and `stream()` call, and per-call `headers=` entries win, matched
case-insensitively:

```python
@property
def _default_headers(self) -> dict[str, str]:
    return {"Accept": "application/vnd.orcid+json"}
```

`request(..., follow_redirects=True | False | None)` defaults to `None`,
which keeps `settings.follow_redirects`. Pass `False` to get the 3xx response
itself so that you can read its `Location` header. Pass `True` to follow
redirects, including to another host (needed for content negotiation through
doi.org).

`request(..., retry=True | False | None)` defaults to `retry=None`, which
retries only idempotent methods (`GET`, `HEAD`, `OPTIONS`, `PUT`, `DELETE`).
Pass `retry=True` for read-only `POST` batch and search endpoints, or
`retry=False` to disable retries for a single call.

`stream(method, path, ...)` is an async context manager (sync context manager
on `BaseApiSyncClient`) for downloading files or bulk dumps incrementally with
auth, rate limiting, `_on_response()`, single-retry 401 refresh, and typed
error mapping.

`_parse_body(response)` and `get_json(path, ...)` decode JSON while mapping
malformed payloads to `APIError`. For XML answers, call
`decode_xml(response)` from `bibliofabric` where the resource reads the
body; it returns the root `Element` and raises `APIError` with the body
quoted when the body is not well-formed XML.

When the upstream also serves OAI-PMH 2.0, mount the shared harvester as a
cached `client.oai` property that returns
`OaiPmhResource(client, endpoint=<absolute endpoint URL>,
error_status=<status of OAI error bodies, or None>)` from
`bibliofabric._async.oai`; the generated twin binds `OaiPmhSyncResource`.
Pass the answer models from `bibliofabric.oai`.

## 7. Resource clients (`_async/resources.py`)

Subclass `Resource[E]` per endpoint and override only the hooks where your
API deviates from the defaults:

```python
from collections.abc import Sequence
from typing import Any

import httpx

from bibliofabric import Resource, normalize_doi, validate_model

from ..dialect import DIALECT
from ..models import Work


class WorksResource(Resource[Work]):
    path = "works"
    model = Work
    dialect = DIALECT
    batch_size = 500

    def _normalize_id(self, value: str) -> str:
        return normalize_doi(value)

    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        # Override chunk transport for POST-batch APIs while inheriting
        # chunking, deduplication, concurrency, validation, on_error, and keying.
        params = {"fields": ",".join(select)} if select else None
        response = await self._client.request(
            "POST",
            f"{self.path}/batch",
            params=params,
            json={"ids": chunk},
            retry=True,
        )
        raw = self._client._parse_body(response)
        records = [item for item in raw if isinstance(item, dict)]
        return records, response
```

Several `Resource[E]` details are worth knowing. The hook checklist is
`_build_filter_params()`, `_format_sort()`, `_build_batch_params()`,
`_fetch_batch_chunk()`, `_normalize_id()`, `_record_keys()`, `_item_path()`,
`_default_params()`, `_search_path()`, `_build_search_body()`, and
`_next_cursor()`.

`_default_params()` returns a `Mapping[str, Any]` (default `{}`) sent as query
parameters with every list request (`search()`, `iterate()`, `count()`, and
each `batch_get` chunk). Filter parameters and caller-supplied `params=` take
precedence, so the hook is for API-wide requirements such as Europe PMC's
`format=json`:

```python
def _default_params(self) -> dict[str, str]:
    return {"format": "json"}
```

`_search_path(query)` returns the route for search, `iterate()`, `count()`,
and batch requests. The default returns `self.path`. Override it when the API
carries the query in the path, as DOAJ does with `/search/journals/{query}`.
With such an override, `query=` is accepted even when `dialect.query_param`
is `None`; without one, that combination raises `ConfigurationError`. The
hook receives `None` for `count()` without a query and for batch chunks.

Validation and `on_error`: on the default `on_error="raise"` path,
`search()`, `iterate()`, and `batch_get()` bulk-validate each page and chunk
with a lazily cached `TypeAdapter(list[E])` per subclass, falling back to
per-record validation only on error so that `ValidationError.raw` still carries
the offending payload. Callers can pass `on_error="skip"` and a `failures=[]`
list to collect bad records without aborting a harvest.

For custom endpoints outside `get()` and `search()`, validate payloads with
`validate_model(Model, data, request=response.request, response=response)`,
so that Pydantic errors consistently raise `bibliofabric.ValidationError`.

## 8. Exports (`__init__.py`)

Re-export both async and generated sync classes from your package root so that
users never import from `_async` or `_sync` directly:

```python
from ._async.client import ExampleClient
from ._async.resources import WorksResource
from ._sync.client import ExampleSyncClient
from ._sync.resources import WorksSyncResource
from .config import ExampleSettings
```

## 9. Testing and quality gates

Write offline unit tests in `packages/bibliofabric/tests/example/_async/` using
`pytest-httpx` (never import `asyncio` in `_async` tests; use
`_concurrency` primitives if testing concurrency). The repository ships no
live-network tests; the example scripts are the live checks. The root
`conftest.py` generates the sync copies of these tests into `tests/_sync/`
before every pytest run, and git ignores that directory.

Offline fixtures come from trimmed live payloads. One payload per model is
not enough to trust its field types. Before you call the models done, pull a
few hundred real records through the client with
`iterate(..., on_error="skip", failures=failures)` and check that the
`failures` list stays empty. A model typed from a single record can reject
most real records, for example a keyword field typed as a list of objects
where the API serves plain strings.

Before opening a pull request, run every gate from the repository root:

```bash
uv run python scripts/unasync.py
uv run python scripts/unasync.py --check
uv run ruff check
uv run ruff format --check
uv run ty check packages/bibliofabric/src packages/bibliofabric/tests packages/bibliofabric/examples tests scripts/unasync.py
uv run pytest packages/bibliofabric/tests/example
uv run mkdocs build --strict
```

`ty` must pass with zero diagnostics and zero suppression comments
(`# ty: ignore` / `# type: ignore`).

## 10. Registration checklist

When adding a new client to `utsmok/bibliofabric`:

1. **Sync generation:** Run `uv run python scripts/unasync.py` and commit the
   generated `_sync/` modules of the subpackage and of its tests.
2. **Documentation (`mkdocs.yml`):** Add the client's pages under
   `docs/<client>/` and register them under `nav:` in the `Clients` section.
   Add a row to the client table in `docs/index.md` and mirror it in the
   root `README.md`; the repository-level test in `tests/` fails when the
   two tables drift apart.
3. **Exports:** `__init__.py` lists every public name in `__all__`.
   `tests/test_public_exports.py` checks this for every subpackage it finds,
   and `tests/test_unasync_script.py` covers the generator.
4. **Changelog:** Add a Keep a Changelog entry to
   `packages/bibliofabric/CHANGELOG.md` under `Unreleased`.
5. **Release:** Bump `version` in `packages/bibliofabric/pyproject.toml` and
   push a `v<version>` tag. CI validates the tag, builds the wheel and sdist,
   publishes to PyPI via OIDC, and creates the GitHub Release from that
   changelog.
