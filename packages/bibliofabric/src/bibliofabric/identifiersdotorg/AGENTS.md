# bibliofabric.identifiersdotorg: Project Guide

bibliofabric.identifiersdotorg is an async + generated-sync Python client
for the Identifiers.org resolution and registry APIs.

## Architecture

One generic framework layer (bibliofabric) plus an Identifiers.org
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`IdentifiersDotOrgSyncClient`,
`NamespacesSyncResource`, `ResourcesSyncResource`, `InstitutionsSyncResource`,
`LocationsSyncResource`):

```
IdentifiersDotOrgClient / IdentifiersDotOrgSyncClient   # _async/client.py -> _sync/client.py
 ├─ resolve, reverse, similar, namespace_usage, download_resolver_dataset
 ├─ namespaces        # _async/namespaces.py -> _sync/namespaces.py (cached_property)
 ├─ resources         # _async/resources.py  (registry providers)
 ├─ institutions      # _async/institutions.py
 └─ locations         # _async/locations.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `IdentifiersDotOrgClient(BaseApiClient)`. No credentials; constructor order is `settings, *, base_url, http_client, mailto`. Base URL `https://resolver.api.identifiers.org`; registry routes are absolute URLs off `REGISTRY_API_BASE_URL` because the hosts differ. `_default_headers` sends `Accept: application/json`. The resolver verbs (`resolve`, `reverse`, `similar`) are client methods, following the `doi` client precedent for a resolution service. `resolve()` builds the absolute URL itself, because a relative path with a colon parses as a URI scheme, and maps the upstream 400 error envelope to `NotFoundError` carrying `errorMessage`. `_reverse()` reads both payload shapes (one object for `byPrefix`, a list for `bySimilarity`) and maps the 204 to `None` or `[]`. `namespace_usage()` reads the registry statistics route. `download_resolver_dataset()` streams the snapshot through `BaseApiClient.download()`. |
| `dialect.py` | `IDORG_DIALECT`: `page` from 0, `size` default 20 and capped at 1000 (`REGISTRY_MAX_PAGE_SIZE`; a 1000 page holds every namespace, institution, and location, resources take two pages), `sort` supported in Spring spelling via `spring_sort()` (the base converts `field:asc` to `field,asc`), no query, cursor, or select parameter. Constants for both hosts and the dataset URL. |
| `_async/base.py` | `IdorgResource[E]`: `batch_size = 0` and an overridden `batch_get` raising `ConfigurationError` (no multi-id route), the sort conversion, `_fetch_search_route()` (typed `Page` from a `search/...` route, paged or unpaged), and `_fetch_all()` (walks pages at `size=1000` until the reported total or an empty page; an unpaged answer returns after one request, because the route ignores paging parameters). |
| `_async/namespaces.py` | `NamespacesResource[Namespace]`: `get(id)` by numeric id, `by_prefix()` single record, `by_prefix_start()` and `by_prefix_containing()` full lists. |
| `_async/resources.py` | `ResourcesResource[RegistryResource]`: `by_provider_code()`, `by_namespace()`, `by_namespace_and_provider_code()`; the last two upstream routes are unpaged. |
| `_async/institutions.py` | `InstitutionsResource[Institution]`: `by_name()` (exact, 404 on no match), `by_name_fragment()` (`nameContent`), `by_country_code()`. |
| `_async/locations.py` | `LocationsResource[Location]`: only `path` and `model`; the id is the ISO 3166 country code, and `findByCountryCode` answers the same record as `get()`. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `unwrapper.py` | `IdorgUnwrapper` reads HAL: every list under `_embedded` (the relation key differs per route), `page.totalElements` as the total (`None` on unpaged answers), the envelope rest into `Page.meta`, no cursor. |
| `dataset.py` | `iter_resolver_dataset()` reads the downloaded snapshot lazily, one validated `Namespace` with nested resources at a time; a foreign file raises `ValueError`. |
| `config.py` | `IdentifiersDotOrgSettings(BaseApiSettings)`, env prefix `IDENTIFIERSDOTORG_`. Defaults: 1 request per second, concurrency 2 (no upstream documents a numeric limit). |
| `models/` | Pydantic v2 models with camelCase aliases, `extra="allow"`, `SafeStr`/`SafeList`. `Namespace` and `RegistryResource` carry no numeric `id` on collection routes (the field is optional because dataset copies have it); `Location.country_code` is `None` on the location routes. `Resolution`/`ResolutionPayload` type the resolver envelope; `ReverseMatches` is a `RootModel` for the list payload. |

## Conventions

- Registry collections are small (869 namespaces, 1041 resources, 508
  institutions, 243 locations); `by_` methods return full lists, fetched at
  `size=1000`.
- `sort` accepts `field` or `field:asc|desc` and is converted to
  `field,asc`; sequences raise `ConfigurationError`.
- The registry 404 body is the envelope
  `{"apiVersion": "1.0", "errorMessage": "EntityRepresentationModel not found", "payload": null}`;
  the core maps 404 to `NotFoundError` before the body is read.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/identifiersdotorg`, and verify
against the live APIs with the scripts in
`packages/bibliofabric/examples/identifiersdotorg/`.

## Testing

`tests/identifiersdotorg/_async/` is the source of truth; the root
`conftest.py` generates the sync twins in `tests/identifiersdotorg/_sync/`
before every pytest run, and they are not committed.
`tests/identifiersdotorg/test_sync_in_event_loop.py` is hand-written and
lives outside `_async/` for that reason. Tests use pytest-httpx: registry
mocks must match the absolute registry URLs, and responses are consumed in
registration order. `conftest.py` builds settings with every field
explicit (`_env_file=None`) and provides a `hal_page()` builder.
`test_models.py` and `test_dataset.py` run without I/O against fixtures
trimmed from real payloads (`tests/identifiersdotorg/fixtures/`), including
`dataset_trimmed.json` cut from a real `getResolverDataset` download.

## Known gaps

- The ALPS profile routes (`restApi/profile/...`) answer 401 and are not wrapped.
- The `rewriteForEmbeddedPrefixes` dataset variant is not wrapped; the client downloads the plain dataset.
- Prefix registration (`prefixRegistrationApi/*`) is a write workflow and not wrapped; upstream asks not to use the live endpoint for testing.
- The statistics route is upstream trial software and may disappear.
- The undocumented HAL sub-resource routes (for example
  `namespaces/{id}/resources`) are not wrapped.
