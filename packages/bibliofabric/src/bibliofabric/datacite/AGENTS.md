# bibliofabric.datacite: Project Guide

The DataCite client (`bibliofabric.datacite`) is an async + generated-sync Python client for the DataCite
REST API (https://api.datacite.org).

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`DataCiteSyncClient`, `DoisSyncResource`, and so on):

```
DataCiteClient / DataCiteSyncClient    # _async/client.py -> _sync/client.py
 ├─ dois, activities                          # _async/dois.py -> _sync/dois.py
 ├─ clients, client_prefixes                  # _async/registry.py -> _sync/registry.py
 ├─ providers, provider_prefixes
 ├─ repositories, prefixes
 ├─ events                                    # _async/events.py -> _sync/events.py
 └─ graphql                                   # _async/graphql.py -> _sync/graphql.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DataCiteClient(BaseApiClient)` with `JsonApiUnwrapper(cursor_param="page[cursor]")`, `Accept: application/vnd.api+json`, cached resource properties, and the `mailto=` User-Agent shortcut. No credentials, ever. |
| `dialect.py` | `DATACITE_DIALECT` (`page[size]`, `page[number]`, `page[cursor]` start `"1"`, `sort`, `query`, `fields[dois]`, max page size 1000), `dialect_with()` to re-point `select_param` per resource, and the per-route sort sets `DATACITE_SORT_OPTIONS` (`/dois`), `DATACITE_ACCOUNT_SORT_OPTIONS`, and `DATACITE_EVENT_SORT_OPTIONS`. |
| `_async/resources.py` | `DataCiteResource` serializes filters as one query parameter per criterion with comma-joined sequence values, rejects a `sort` outside the route's `_sort_options` set, and guards numbered paging past record 10,000; `DataCiteDoiResource` normalizes DOI ids with `bibliofabric.ids.normalize_doi`. |
| `filters.py` | `DoiFilters`, `ClientFilters`, `ProviderFilters`, `RepositoryFilters`, `PrefixFilters`, `ClientPrefixFilters`, `ProviderPrefixFilters`, and `EventFilters` with hyphenated aliases. Values serialize through the core `bibliofabric.filters.serialize_filter_params` (sequences join with commas, booleans lowercase). |
| `models/common.py` | `DataCiteResource` flattens the JSON:API envelope in a before-validator (attributes merge into the top level, `relationships` and `links` kept); `JsonApiRelationship`/`JsonApiIdentifier`; `resource_ids()`. |
| `models/doi.py` | `DataCiteDoi` with the full attribute set, helpers `title`, `resource_type`, `client_id`, `provider_id`; string affiliations and string-or-object publishers are coerced. |
| `models/registry.py` | `DataCiteClientRecord` (named to avoid the `*Client` sync-rename collision), `DataCiteProvider`, `DataCiteRepository`, `DataCitePrefix`, `DataCiteClientPrefix`, `DataCiteProviderPrefix`, `DataCiteEvent` (hyphenated attribute aliases), `DataCiteActivity`, `DataCiteTotals`, `Issn`, `FacetCount`. |
| `_async/dois.py` | `DoisResource` (`/dois`, `activities()`, `by_related_identifier(doi, max_pages=5, relation_types=None)`: the reverse query `relatedIdentifiers.relatedIdentifier:("<doi>" OR "https://doi.org/<doi>")` on numbered pages of 100, deduplicated by DOI, relation filter read from the entry that names the DOI) and `ActivitiesResource` (global `/activities`). |
| `_async/registry.py` | `ClientsResource`, `ProvidersResource`, `RepositoriesResource`, `PrefixesResource` (each with `dois()` and, for the first, second, and fourth, `totals()`), `ClientPrefixesResource`, `ProviderPrefixesResource`. `PrefixesResource.totals()` rejects a blank `client_id` before sending and reads a `204 No Content` as no entries; every `dois()` accepts `filters=` next to the scoped id. |
| `_async/events.py` | `EventsResource`. |
| `_async/graphql.py` | `GraphqlResource.query()`: one `POST /graphql` per query with `retry=True`; returns the `data` object unvalidated and raises `APIError` (body attached) for a rejected query (400) or a failed field (200 with `errors`). Queries only; mutations need a token. |

## Conventions

- Base URL `https://api.datacite.org`. Envelope is JSON:API 1.0; the
  unwrapper reads totals from `meta.total` and cursors from `links.next`.
- Filters travel as one query parameter per criterion. The API silently
  ignores unknown parameters, so the filter models are the safety net.
- `iterate()` walks `page[cursor]` (no depth limit, `created` ascending);
  `search()` defaults to numbered paging, capped at 10,000 records upstream.
- Settings: `DataCiteSettings`, env prefix `DATACITE_`, 1.5 req/s (3 with `mailto`) and
  concurrency 3 by default (documented anonymous limit: 500 requests per
  5 minutes, no rate-limit headers are sent).
- No login routes are wrapped; see `docs/datacite/upstream-quirks.md`.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits:
regenerate twins with `uv run python scripts/unasync.py` and run the offline suite
with `uv run pytest packages/bibliofabric/tests/datacite`. To verify behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/datacite/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the
`tests/_sync/` twins before every pytest run, and they are not committed (plus
hand-written `tests/test_sync_in_event_loop.py`).
pytest-httpx carries the responses; request-shape tests assert the bracketed
parameter names (`page[size]`, `page[cursor]`, `fields[dois]`). Real
payloads trimmed to one record live in `tests/fixtures/`. Offline model
tests sit directly under `tests/`; the shared settings behavior is tested in
`packages/bibliofabric/tests/test_settings_matrix.py`.
