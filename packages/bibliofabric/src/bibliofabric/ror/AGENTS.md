# bibliofabric.ror: Project Guide

The Ror client (`bibliofabric.ror`) is an async + generated-sync Python client for the ROR API v2.

## Architecture

One generic framework layer (bibliofabric) plus a ROR-specific overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`RorSyncClient`, `OrganizationsSyncResource`, `DumpsSyncResource`):

```
RorClient / RorSyncClient     # _async/client.py -> _sync/client.py
 ├─ organizations                    # _async/organizations.py -> _sync/organizations.py (cached_property)
 └─ dumps                            # _async/dumps.py -> _sync/dumps.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `RorClient(BaseApiClient)`. No credentials. Keyword-only `mailto=` puts a contact address in the `User-Agent` (explicit argument wins over `RorSettings.mailto`). `default_headers` sends `Accept: application/json`. `rate_class()` puts requests to `zenodo.org` in the `zenodo` rate class. `heartbeat()` calls `GET /heartbeat` on the API host. Exposes `organizations` and `dumps` as cached properties. |
| `dialect.py` | Constants. `ROR_API_BASE_URL`, `ROR_HEARTBEAT_PATH`, the Zenodo base URL, host, community, and concept record id of the dumps, `ZENODO_SEARCH_PAGE_SIZE` (25), `ROR_PAGE_SIZE` (20), `ROR_MAX_PAGE` (500), the organization types, the record statuses, the eight filter keys, and `ROR_DIALECT` (no page-size parameter, no sort, no select, `page` from 1, `max_offset` 9980). |
| `_async/resources.py` | `RorResource[E]`: one `filter=key:value` parameter built in `_build_filter_params`, bare-id normalization (accepts the bare id, `https://ror.org/<id>`, and `ror.org/<id>`), and `exists()` through `GET` because `HEAD` answers 403. `_query_options()` merges `query.advanced` and `all_status`. |
| `_async/organizations.py` | `OrganizationsResource`. `search`, `iterate`, `count`, `collect`, and `first` gain `advanced=` and `all_status=` and raise `ConfigurationError` for `page_size=` and for `query` together with `advanced` (ROR rejects the combination). Adds `match_affiliation`, `by_external_id` (exact `external_ids.all` phrase through `query.advanced`, `id_type` applied client-side), and `by_funder_doi`. `DumpsResource` (in `_async/dumps.py`) lists releases through `releases()`. |
| `_async/dumps.py` | `DumpsResource`: `releases(limit=)` reads the Zenodo search with `all_versions=true` and pages by 25, keeping the page size constant across pages; `latest()` reads the concept record and follows its redirect to the newest release; `download(dump, dest)` streams the zip through the core `download()` helper (temporary file next to `dest`, then move, so an interrupted download leaves no partial file). |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `filters.py` | `OrganizationFilters` with dot-notation aliases and `extra="allow"`; `external_id_query()` builds the `query.advanced` clause for one external id. |
| `unwrapper.py` | `RorUnwrapper`: `items`, `number_of_results`, facets into `Page.meta`, `ConfigurationError` on an `errors` envelope (a list or a string), and `APIError` on a body of another shape. |
| `config.py` | `RorSettings(BaseApiSettings)`, env prefix `ROR_`, `.env` support. Defaults: 0.15 requests per second and concurrency 1 anonymously (at most 50 per 5 minutes), rising to 6 requests per second and concurrency 5 when `client_id` (`ROR_CLIENT_ID`) is set, plus the rate class `zenodo` at 0.5 requests per second on both tiers. |
| `dump.py` | Pure functions. `iter_dump_records(path)` reads the JSON member of a dump zip one record at a time (it prefers a `*_schema_v2.json` member and raises when the member is not a closed, comma-separated array); `index_external_ids(records, id_type)`; `compact_external_id(value)`. The v1 zips hold two JSON members, a schema v1 file listed first and the `*_schema_v2.json` file; v2 zips hold one `.json` file. |
| `crosswalk.py` | `fundref_id_from_doi` and `fundref_doi_from_id` for the Crossref Funder Registry prefix `10.13039/`. |
| `models/` | Pydantic v2 models (`Organization`, `AffiliationMatch`, `RorDump`, and their parts), `extra="allow"`, SafeList/SafeStr from bibliofabric. |

## Conventions

- Base URL `https://api.ror.org/v2`. No authentication. Dumps come from `https://zenodo.org/api`.
- Pages hold 20 records, pages 1 to 500. No sort, select, cursor, or page size. A query that needs page 501 raises `ConfigurationError`; it does not stop quietly.
- A rejected request answers HTTP 200 with `{"errors": [...]}` and raises `ConfigurationError`. A body without an `items` list raises `APIError`.
- `query` and `query.advanced` cannot be combined.
- Filters: one `filter=key:value` parameter; a list value repeats the key (OR); keys are joined with commas (AND).
- Only active records answer a search unless `all_status=True`.
- Rate limits: ROR documents 2,000 requests per 5 minutes with a `Client-Id` header and 50 per 5 minutes without one, but enforces neither while client id registration is paused; when `ROR_CLIENT_ID` or `client_id` is configured, `bibliofabric.ror` sends `Client-Id` to the ROR API host only (never to Zenodo). The anonymous Zenodo search accepts 30 requests per minute and 25 records per page.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/ror`. To check behavior against the real API, run the example scripts in `packages/bibliofabric/examples/ror/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. `tests/test_sync_in_event_loop.py` is hand-written. Tests without I/O live directly under `tests/` and run once (`test_dump_reader.py`, `test_crosswalk.py`); the shared settings behavior is tested in `packages/bibliofabric/tests/test_settings_matrix.py`. Tests use pytest-httpx: responses are registered with `add_response(json=...)`, and the outgoing shape is asserted through `httpx_mock.get_requests()`. Real payload fixtures live in `tests/fixtures/`.

## Known gaps

- ROR sends no rate-limit headers and registration for API client ids is paused; once it opens, add the client id through `default_headers`.
- The API cannot OR two different filter keys, and it reaches at most 10,000 records per query. Use the dump for complete lists.
- `external_ids.all` cannot be searched for a value that contains a double quote, a backslash, or a colon.
