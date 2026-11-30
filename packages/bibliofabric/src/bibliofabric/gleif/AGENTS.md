# bibliofabric.gleif: Project Guide

The Gleif client (`bibliofabric.gleif`) is an async + generated-sync Python
client for the GLEIF API, a JSON:API service.

## Architecture

One generic framework layer (bibliofabric) plus a GLEIF-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`GleifSyncClient`,
`LeiRecordsSyncResource`, ...):

```
GleifClient / GleifSyncClient   # _async/client.py -> _sync/client.py
 ├─ lei_records                 # _async/records.py -> _sync/records.py (cached_property)
 ├─ autocompletions             # _async/resources.py (cached_property)
 ├─ fuzzy_completions           # _async/resources.py
 ├─ fields ... registration_agents   # ten registry code-list resources
 └─ export_lei_records()        # client method, bytes return
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `GleifClient(BaseApiClient)`. No credentials. `default_headers` sends `Accept: application/vnd.api+json`. `export_lei_records(fmt, filters, sort)` requests `https://api.gleif.org/export/v1/lei-records.{csv,xlsx,json}` with `Accept: */*` and returns the raw bytes (at most 5,000 records per request). |
| `dialect.py` | `GLEIF_API_BASE_URL`, `GLEIF_EXPORT_BASE_URL`, `GLEIF_EXPORT_FORMATS`, `GLEIF_MAX_PAGE_SIZE` (200), `GLEIF_SEARCH_FIELDS`, and `GLEIF_DIALECT` (`page[number]`/`page[size]`, no cursor, iterate at page size 200). |
| `unwrapper.py` | `GleifUnwrapper`: `data` results, `meta.pagination.total` as the page total, no cursor. |
| `_async/resources.py` | `GleifResource[E]` wraps every filter criterion into its own `filter[<key>]` parameter; `GleifLeiResource` normalizes ids through `normalize_lei` and batches `get` calls into comma-joined `filter[lei]` chunks of 100. `_collect_path` walks numbered pages and stops on `lastPage`, an empty page, or the total. The ten registry resources live here. |
| `_async/records.py` | `LeiRecordsResource`: one relationship method per live route under `/lei-records/{lei}` (`direct-parent`, `ultimate-parent`, `direct-children`, `ultimate-children`, the `*-relationship` routes, the two reporting-exception routes, `lei-issuer`, `managing-lou`, `associated-entity`, `successor-entity`, `isins`, `field-modifications`). |
| `filters.py` | `LeiRecordFilters`, `FieldModificationFilters`, `CompletionFilters` with dot-notation aliases. Only keys that answered 200 live are declared; the API rejects unknown filter keys with 400. |
| `models/` | `records.py` (`LeiRecord`, `Entity`, `Registration`, `RelationshipRecord`, `Isin`, `FieldModification`), `codes.py` (registry models), `common.py`. The mapped-identifier attributes (`bic`, `mic`, `ocid`, `qcc`, `spglobal`) are `str | list[str] | None` because the API sends both shapes. |
| `config.py` | `GleifSettings(BaseApiSettings)`, env prefix `GLEIF_`. Defaults: 0.95 requests per second (60 per minute budget), concurrency 3. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |

## Conventions

- Base URL `https://api.gleif.org/api/v1/`. No authentication. Content type
  `application/vnd.api+json`.
- Paging is `page[number]` (from 1) and `page[size]` (1 to 200, default 15);
  `page[size]` is always sent. `page[cursor]` answers 500.
- Unknown query parameters and unknown filter keys answer 400, so
  `LeiRecordFilters` declares only verified keys.
- A missing route answers a bare 404; a missing relation of an existing
  record answers 404 with `Related resource not found`. Both raise
  `NotFoundError`.
- The Golden Copy and delta files are full downloads outside the API; there
  is no dump loader here.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/gleif`, and check behavior
against the real API with the scripts in
`packages/bibliofabric/examples/gleif/`.

## Testing

`tests/gleif/_async/` is the source of truth; the root `conftest.py`
generates the sync twins under `tests/gleif/_sync/` before every pytest
run, and they are not committed. `test_sync_in_event_loop.py` is
hand-written. Tests use pytest-httpx; real payload fixtures live in
`tests/gleif/fixtures/`, captured from the live API.
