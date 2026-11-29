# Crossref — Project Guide

## What It Is

The Crossref client (`bibliofabric.crossref`) is a Python client library for the [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), shipping an async client (`CrossrefClient`) and a generated sync twin (`CrossrefSyncClient`). It covers the works, journals, funders, members, types, prefixes, and licenses endpoints, the beta Data Citations API, and the retraction helpers on `Work`, with typed Pydantic models. It sits on the shared bibliofabric core, which owns HTTP, retries, per-class pacing, paging, and the generic `ResourceClient` / `SyncResourceClient`.

## Architecture

```
CrossrefClient (_async/client.py, extends bibliofabric.BaseApiClient)
 ├─ generated sync twin: CrossrefSyncClient (_sync/client.py, via scripts/unasync.py)
 ├─ resolves credentials: auth_strategy > plus_token (HeaderAuth) > mailto (QueryParameterAuth) > NoAuth
 │   (mailto is always propagated into settings so User-Agent carries mailto: even with plus_token)
 │   (keyword-only constructor shortcuts: mailto=, plus_token=, auth_strategy=, base_url=, http_client=;
 │    an explicit argument wins over the settings value; a caller-owned http_client stays open on aclose())
 ├─ pool-aware defaults (when rate_limits / max_concurrency / max_requests_per_second unset): Plus 50/50 (10 conc), Polite 10/3 (3 conc), Public 5/1 (1 conc), every pool's `datacitations` class at 3; on_response tracks last_pool & last_rate_limit_headers (including the beta route's singular `x-rate-limit` header)
 ├─ CrossrefUnwrapper (unwrapper.py): message / message.items / total-results / next-cursor
 └─ cached_property resources (_async/*.py + generated _sync/*.py), all on CrossrefResourceClient (_async/dialect.py):
     ├─ _WorksListResource    list/search/iterate/count/facets/sample/batch for works
     │    ├─ WorksResource        /works  (+ get, exists, agency, latest_version(update_types=...), retractions & is_retracted on Work)
     │    └─ ScopedWorksResource  /{parent}/{id}/works (single-work methods omitted statically & at runtime)
     │         └─ FunderWorksResource  /funders/{id}/works with include_descendants=True
     ├─ DataCitationsResource /beta/datacitations (own URL beside /v1; search/iterate/collect/first/count; 0-based page numbers; invalid records skippable via on_error/failures)
     ├─ JournalsResource     /journals (CrossrefOffsetDialect; + dois_by_year, works)
     ├─ FundersResource      /funders  (CrossrefOffsetDialect; + descendants, works)
     ├─ MembersResource      /members  (CrossrefOffsetDialect; + works)
     ├─ TypesResource        /types    (CrossrefUnpagedDialect: single unpaged fetch for count/iterate; + works)
     ├─ PrefixesResource     /prefixes (no list route; search/count/iterate raise ConfigurationError)
     └─ LicensesResource     /licenses (CrossrefOffsetDialect; list/iterate only; get/exists/batch_get raise ConfigurationError)
```

| Layer | File(s) | Role |
|-------|---------|------|
| Client | `_async/client.py` (`_sync/client.py`) | `CrossrefClient(BaseApiClient)`; credential resolution; pool-aware default pacing; `on_response` header tracking; base URL `https://api.crossref.org/v1`; `rate_class()` split. |
| Dialect | `dialect.py`, `_async/dialect.py` | `CrossrefDialect` (works: `rows`/`offset`/`cursor`, `max_offset=10_000`, `count_page_size=0`), `CrossrefOffsetDialect` (non-works: `cursor_param=None`, `sort_param=None`, `select_param=None`, `max_offset=10_000`, `count_page_size=0`), `CrossrefUnpagedDialect` (`/types`), and `CrossrefResourceClient`: single `filter=` param with repeated-key OR, `sort="field:desc"` split & order validation, `supports_filter` guard, `offset + rows <= 10000` & `page >= 1` guards, cursor+date-sort rejection, `iterate()` defaulting to 1000 rows, `safe=""` `item_path()` encoding. |
| Resources | `_async/{works,journals,funders,members,types,prefixes,licenses,datacitations}.py` | Per-route subclasses (with generated `_sync/*.py` twins): `path`, `model`, `filters_model`, `supports_filter` flag, id normalization (`normalize_doi`, `normalize_issn`, `str(int)` ids). `DataCitationsResource` bypasses `CrossrefResourceClient`: the route sits beside `/v1`, pages by page number, and is not a `ResourceClient` route. |
| Filters | `filters.py` | `WorksFilters` (full filter list with list/OR support), `MemberFilters`, `FunderFilters`; aliases to kebab-case wire names, `extra="allow"`. |
| Unwrapper | `unwrapper.py` | Crossref envelope → bibliofabric `Page` (`meta` = `message` minus `items`, so facets surface). |
| Models | `models/` | `base.py` shared types (`SafeInt` coerces `None` to `0`, `IdSafeStr` strips `id.crossref.org` URIs, `Event.sponsor` is `SafeList[str]`), `work.py`, `entities.py`, `agency.py`, `datacitation.py`. All `extra="allow"`. |
| Config | `config.py` | `CrossrefSettings(BaseApiSettings)`, env prefix `CROSSREF_`; `mailto`, `plus_token` (hidden from `repr()`); polite defaults `{"single": 10.0, "list": 3.0, "datacitations": 3.0}`, 3 concurrent (overridden per pool in `CrossrefClient` unless explicitly set). |

`ScopedWorksResource` gets its per-parent route through the core's `ResourceClient(client, path=...)` constructor argument.

## Tech Stack

- Python 3.12+, managed with `uv`
- **bibliofabric**, which owns HTTP, retries, pacing, and paging
- **pydantic v2** + **pydantic-settings** for models and config
- **httpx** for async and sync HTTP (via bibliofabric); stdlib `logging`

## Project Structure

```
src/bibliofabric/crossref/
  config.py, dialect.py, filters.py, unwrapper.py
  _async/                # single source of truth for I/O (client, dialect, resources)
  _sync/                 # generated sync twins (run scripts/unasync.py)
  models/                # base (shared safe types), work, entities, agency, datacitation
tests (`tests/crossref/`)
  _async/                # pytest-httpx behavior suite + test_live_api.py
  _sync/                 # generated sync twins of tests/_async/
  fixtures/              # trimmed live payloads
  test_sync_event_loop.py
examples/                # runnable snippets against the public API
docs (`docs/crossref/`)  # docs site pages (mkdocs build --strict must pass)
```

## Development Commands

Commands live in the root `AGENTS.md`. Package-specific:

```bash
uv run python scripts/unasync.py
uv run pytest packages/bibliofabric/tests/crossref
CROSSREF_MAILTO=... uv run pytest packages/bibliofabric/tests/crossref -m live_api
```

## Key Patterns & Conventions

- **Edit `_async/` only; never hand-edit `_sync/`.** Regenerate sync twins with `uv run python scripts/unasync.py`.
- **Guards mirror API 400s and 404s.** Parameters or endpoints a route rejects raise `ConfigurationError` client-side; never send known-bad requests.
- **Models use `extra="allow"`** and tolerant types because the Crossref spec is incomplete and route shapes differ.
- **Filters serialize to one `filter` param**; list values are the repeated-key OR form.
- **Tests are behavior-focused** with pytest-httpx and trimmed real payloads from `tests/fixtures/`; no tests of private helpers or wiring tautologies.

## Known Issues & Gaps

- Metadata Plus auth is verified by construction only; no live Plus key was available.
- Live-verified quirks (rate limits, route gaps, paging caps) live in `docs/crossref/quirks.md`.
