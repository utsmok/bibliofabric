# bibliofabric.core: Project Guide

The Core client (`bibliofabric.core`) is an async + generated-sync Python
client for the CORE API v3.

## Architecture

One generic framework layer (bibliofabric) plus a CORE-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`CoreSyncClient`,
`WorksSyncResource`, and so on):

```
CoreClient / CoreSyncClient   # _async/client.py -> _sync/client.py
 ├─ works / outputs / journals / data_providers   # shared search route
 ├─ discovery / recommendations                   # POST-only routes
 └─ (all resources as cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `CoreClient(BaseApiClient)`. Resolves the key (explicit `api_key=` > `CORE_API_KEY`; `api_key=""` forces keyless), picks `StaticTokenAuth` (`Authorization: Bearer`) or `NoAuth`. Exposes the six resources as cached properties. It has one rate class and one response hook: `_on_response` copies the `x-ratelimit-*` headers into `last_rate_limit_headers` and feeds the limiter's quota hold itself (`update_quota("default", remaining, reset_in)`), because the core `quota_headers` hook reads the reset as a number and CORE sends an ISO datetime (`x-ratelimit-retry-after`). `_is_retryable` vetoes 429, since a refused request already counted. Ported from fetchpdf. |
| `dialect.py` | Constants: `CORE_DIALECT` (`limit` page size, `offset` paging with `max_offset=10_000`, `q` query, no cursor/sort/select), `ENTITY_TYPES`, the works download `accept`/`format` enums. |
| `_async/dialect.py` | `CoreResource[E]`: `entity_type` per resource, `_search_path` returning `search/{entity}/` (the GET route's trailing slash) and raising `ConfigurationError` for a missing query (CORE has no unfiltered listing), `search_post()` over `POST search/{entity}` with native-typed body, `aggregate()` over `POST search/{entity}/aggregate` returning the raw JSON body (the stats shape is not fixed in the document), and `_validate_children()` for routes that answer another entity's records. `batch_size = 0`: CORE has no batch route. |
| `_async/{works,outputs,journals,data_providers}.py` | One resource per entity: per-id `stats()`, plus `works.outputs()`/`works.tei()`/`works.download()`, `outputs.history()`/`outputs.raw()`/`outputs.download()`, and `data_providers.stats_history()` (POST body) and `data_providers.outputs()` (scoped GET search with `sort`, default upstream `relevance`). `_async/discovery.py` holds `DiscoveryResource.find()` and `RecommendationsResource.find()` (both POST with document-required bodies). |
| `_sync/*.py` | Generated sync twins from `_async/*.py` via `scripts/unasync.py`; never edit by hand. |
| `models/` | Pydantic v2 models, `extra="allow"`, `populate_by_name`. `common.py` holds the tolerance helpers: `_wire`/`_field`/`_list_field` alias every field under both the camelCase production spelling and the snake_case document spelling; `CoreDatetime` maps `""` to `None`; `AuthorList`, `LinkList`, `IdentifierList`, `JournalSummaryList`, `ReferenceList`, `LanguageField` wrap legacy scalar elements into the object shape. |
| `unwrapper.py` | `CoreUnwrapper`: `results`, `total` under `totalHits` and `total_hits`, `next_cursor` always `None` (offset paging), `meta` keeps the envelope minus `results`. |
| `config.py` | `CoreSettings(BaseApiSettings)`, env prefix `CORE_`, defaults 0.15 requests per second and concurrency 1 (the tightest documented per-minute cap), `api_key` with `repr=False`. |

## Conventions and upstream facts

- Base URL `https://api.core.ac.uk/v3`. Auth: optional Bearer key; keyless
  requests work at the small documented quota (100 tokens/day, 10/min).
- One search route for four entity types; the records of
  `search/{entityType}` validate against the resource's own model.
- `filters=` is deliberately absent from search: CORE scopes through the
  query language inside `q` (`title:"..."`, `yearPublished>2018`).
- The published document is the source of every route; one live check on
  2026-12-28 confirmed the search route and the `x-ratelimit-*` headers
  (`limit`, `remaining`, `retry-after` as an ISO datetime). A DOI search can
  return a grant report filed under the paper's DOI. See
  `docs/core/upstream-quirks.md`.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py` and run the suite with
`uv run pytest packages/bibliofabric/tests/core`.

## Testing

`tests/core/_async/` is the source of truth; the root `conftest.py`
generates the sync twins under `tests/_sync/` before every pytest run, and
they are not committed. `tests/core/test_settings.py` runs once, outside
the twins. Tests use pytest-httpx with responses registered by JSON only
(never by URL: the query string must stay free), and fixtures under
`tests/core/fixtures/` are recorded payloads written from the published
document, in both field spellings. Settings are built with every field
explicit and `_env_file=None`, so exported `CORE_API_KEY` variables cannot
change what a test observes.
