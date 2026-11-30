# bibliofabric.raid: Project Guide

The Raid client (`bibliofabric.raid`) is an async + generated-sync Python client for the RAiD Federation API at `https://api.raid.org`.

## Architecture

Resource-based client in the standard shape: `RaidClient(BaseApiClient)` holds the resources as `cached_property` attributes, the pure modules (config, dialect, filters, unwrapper, models) sit at the subpackage root, and the I/O modules under `_async/` are the single source of truth for the generated `_sync/` twins.

| File(s) | Role |
|---|---|
| `_async/client.py` | `RaidClient(BaseApiClient)`. No credentials; `Accept: application/json` on every request via `_default_headers`; `mailto=` shortcut for the `User-Agent`. Resources: `raids`, `service_points`. |
| `_async/resources.py` | `RaidResource[E]`, the resource base: `_normalize_id` (core `normalize_raid`), `_item_path` (builds `raid/{prefix}/{suffix}` with the handle slash unquoted; a percent-encoded slash is a 404 upstream), `_build_filter_params` (individual query parameters; raises `ConfigurationError` for more than one identifier filter), and `_time_options` (merges `updatedSince`/`createdSince` into `params`). |
| `_async/raids.py` | `RaidsResource` (`path="raid"`, `batch_size=0`) overrides `search`/`iterate`/`collect`/`first`/`count` to add `updated_since` and `created_since`, and adds `by_prefix()` for `/raid/{prefix}/` (custom `_walk_pages` walk). `ServicePointsResource` is a plain class (like Europe PMC's `GrantsResource`) with one `list()` method, because `/service-point/` answers an unpaged bare JSON array. |
| `dialect.py` | `RAID_API_BASE_URL`, `RAID_DEMO_API_BASE_URL`, `RAID_MAX_PAGE_SIZE` (100), `RAID_DEFAULT_PAGE_SIZE` (25), `RAID_MAX_QUERY_CHARS` (200), `RAID_DIALECT` (cursor paging: `cursor_param="cursor"`, `cursor_start=None`, `page_size_param="limit"`, `query_param="q"`, no sort/select/page/offset). |
| `config.py` | `RaidSettings` (prefix `RAID_`): 2 req/s, concurrency 2, courtesy pace because the API enforces no rate limit. |
| `filters.py` | `RaidFilters` (one field per identifier query parameter, `by_alias` wire names), `IDENTIFIER_FILTERS`, `raid_filter_params()` (serialize + the one-identifier-filter rule). |
| `unwrapper.py` | `RaidUnwrapper`: `raids`/`totalCount`/`pageInfo.endCursor` envelope, `meta` returns `sources` + `pageInfo`. Errors travel as HTTP statuses, so no 200-with-errors shape to raise on. |
| `models/` | `Raid` (top-level `extra="allow"`; nested models optional and shaped from the live dataset), `ServicePoint`; `Raid.id` is a property over `identifier.id`. |

## Conventions

- Base URL `https://api.raid.org`; demo server `https://api.demo.raid.org` (accepts `base_url=`).
- Record ids are RAiD handle paths (`10.26259/488751`), normalized with the core `normalize_raid` and validated with `is_raid` before they enter a path; `get()` accepts the bare path or a `raid.org`/`raid.org.au` URL.
- The `/raid/{prefix}/` listing is not part of the shared `Resource` paging; `by_prefix()` walks it with `_walk_pages` and returns a list.
- `metadata.created`/`updated` are epoch seconds; the sync windows accept epoch seconds or ISO 8601. The sync workflow passes `page.meta["sources"]["syncFrom"]` back as `updated_since`.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/raid`. To check behavior against the real API, run the example scripts in `packages/bibliofabric/examples/raid/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. `tests/test_sync_in_event_loop.py` is hand-written. Tests without I/O live directly under `tests/` (`test_models.py`). Fixtures under `tests/fixtures/` are trimmed live payloads (one full record, one search page plus its exhausted successor, the service point directory, the error body shape). Tests use pytest-httpx without URL matchers; the outgoing shape is asserted through `httpx_mock.get_requests()`. Settings are built with every field explicit and `_env_file=None`, so the suite ignores `RAID_` variables exported in the shell.

## Known gaps

- The upstream filter aliases `contributor`, `organisation`, and `relatedObject` are not model fields; `params=` passes them through.
- The ETag/`If-None-Match` conditional-request flow is not a client method; call `client.request("GET", "raid/", headers={"If-None-Match": ...})` directly.
- Write operations do not exist upstream (the API is read-only), so nothing is deferred there.
