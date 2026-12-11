# bibliofabric.zenodo: Project Guide

The Zenodo client (`bibliofabric.zenodo`) is an async + generated-sync Python client for the Zenodo REST
API.

## Architecture

One generic framework layer (bibliofabric) plus a Zenodo-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`ZenodoSyncClient`, `RecordsSyncResource`, ...):

```
ZenodoClient / ZenodoSyncClient        # _async/client.py -> _sync/client.py
 |- records: RecordsResource          # _async/records.py (cached_property)
 |- communities: CommunitiesResource  # _async/communities.py (cached_property)
 |- vocabularies: VocabulariesResource         # _async/vocabularies.py (cached_property)
 `- oai: OaiPmhResource                          # bibliofabric._async/oai.py (cached_property; shared core harvester)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `ZenodoClient(BaseApiClient)` on `https://zenodo.org/api` with `ZenodoUnwrapper`; pins `Accept: application/json`. The framework sends the `User-Agent` Zenodo requires. Keyword-only `api_token=` and `mailto=` override the settings values (an explicit `api_token=""` forces anonymous access). `rate_class()` puts the two search routes in the `search` rate class. The `oai` cached property joins `ZENODO_OAI_PATH` onto the origin of `base_url` and builds the shared `OaiPmhResource` with `error_status=422` (the class is in `CORE_CLASS_NAMES` of `scripts/unasync.py`, so the twin binds `OaiPmhSyncResource`). |
| `dialect.py` | `ZENODO_DIALECT` (`size` max 25, `page` from 1, `q`, `sort`, `max_offset` 9,999), `ZENODO_DIALECT_AUTHED` (max 100), `dialect_for(api_token)`, `is_search_route(path, api_path)`, and the OAI constants `ZENODO_OAI_BASE_URL`, `ZENODO_OAI_PATH` (`/oai2d`), and `ZENODO_OAI_ERROR_STATUS` (422). |
| `_async/resources.py` | `ZenodoResource[E]` with the `_merge_params(all_versions=)` helper. |
| `_async/records.py` | `RecordsResource` (`path="records"`): `get()` follows redirects so concept ids answer the newest version; `versions()` lists a concept family; `latest()` follows the 301 of `versions/latest`; `files()` parses the full listing; `download_file()` streams `.../files/{key}/content` to disk through the core atomic download with the client's JSON `Accept` (the route answers 406 to `application/octet-stream`; key is URL-quoted). `search`/`iterate`/`collect`/`first`/`count` add `all_versions` and reject a `sort` outside `RECORD_SORT_OPTIONS` before sending; `export(id, output_format=)` validates `RECORD_EXPORT_FORMATS` locally. |
| `_async/communities.py` | `CommunitiesResource` (`path="communities"`): `search`/`get`/`iterate` on communities, plus `records()` searching the records of one community (`/communities/{slug}/records`, slug URL-quoted, validated through the records client so `on_error` matches `Resource.search()`) and `subcommunities()` listing the children of one community. |
| `_async/vocabularies.py` | `VocabulariesResource`: `search(name)`, `iterate(name)`, `collect(name)`, `first(name)`, `count(name)`, `get(name, id)` on `/vocabularies/{name}` (top-level routes for `TOP_LEVEL_VOCABULARIES`); each method delegates to a private path-bound `ZenodoResource` view. Page size clamps to `ZENODO_MAX_PAGE_SIZE`, pages past `ZENODO_MAX_RESULT_WINDOW` raise before sending, and `limit` guards run before any request. |
| OAI-PMH | Removed from this subpackage: the verbs, parsing, and models moved to the shared core (`bibliofabric.oai`, `bibliofabric._async/oai.py`). `client.oai` returns the shared `OaiPmhResource`: the endpoint is the origin of `base_url` plus `/oai2d`, and `error_status` is 422. Only HTTP 422 answers are read as OAI bodies; other `APIError`s raise, and a non-XML HTTP 200 body raises `APIError`. `noRecordsMatch`/`noSetHierarchy` answer empty pages, `idDoesNotExist` raises `NotFoundError`, the rest raise `ConfigurationError`. With `metadataPrefix="oai_dc"` each record also carries the typed `OaiRecord.dublin_core` parse; other prefixes stay raw XML in `OaiRecord.metadata`. |
| `unwrapper.py` | `ZenodoUnwrapper`: `hits.hits` results, `hits.total`, envelope minus `hits` as `Page.meta`, no cursors; `item()` raises `APIError` for a body that is not a JSON object. |
| `filters.py` | Elasticsearch `q` clause builders (`term`, `phrase`, `community`, `resource_type`, `any_of`, `all_of`). |
| `ids.py` | `normalize_record_id` (bare id, `10.5281/zenodo.*` DOI, `doi.org` URLs of that DOI, `/records/` URLs, `zenodo.org/doi/` DOI URLs) and `normalize_community_slug`. |
| `config.py` | `ZenodoSettings(BaseApiSettings)`, env prefix `ZENODO_`, defaults 2 req/s, concurrency 5, and the rate class `search` at 0.5 req/s. |
| `models/` | Pydantic v2 models, `extra="allow"` everywhere; every `links` field accepts arbitrary JSON values. |
| `_sync/*.py` | Generated; never hand-edit. |

## Conventions

- Base URL `https://zenodo.org/api`. The OAI-PMH endpoint lives at
  `https://zenodo.org/oai2d`.
- Reads need no credentials. The optional `api_token` settings field
  (`ZENODO_API_TOKEN`, or the `api_token=` constructor argument) sends
  `Authorization: Bearer` via
  `StaticTokenAuth` and selects `ZENODO_DIALECT_AUTHED` (page size 100,
  documented but unverified). Write routes remain out of scope.
- Zenodo rejects requests without a `User-Agent`; the framework's
  `effective_user_agent()` covers this. No other default headers.
- Unauthenticated page size caps at 25 (`ZENODO_MAX_PAGE_SIZE`); the
  Elasticsearch `max_result_window` of 10,000 caps deep paging and is
  checked client-side via `max_offset`.
- Verified record sorts: `bestmatch` (default), `mostrecent` (newest
  update first), `-mostrecent` (oldest first)
  (`RECORD_SORT_OPTIONS`). Both order by last update, not publication date.
- Rate limits for callers without a token: the two search
  routes (`/records` and `/communities/{slug}/records`) allow 30 requests
  per minute; every other route allows 133. The client paces the search
  routes in the `search` rate class at 0.5 req/s and everything else at
  2 req/s.
- Errors raise; 400/404 bodies are `{"status", "message"}` and surface as
  `APIError`/`NotFoundError` through the framework mapping.

## Development

Commands live at the workspace root. Package-specific bits: regenerate twins
with `uv run python scripts/unasync.py`, offline suite
with `uv run pytest packages/bibliofabric/tests/zenodo`. To check behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/zenodo/`.

## Testing

`tests/_async/` is the source of truth (the root `conftest.py` generates the
sync copies in `tests/_sync/` before every pytest run, and they are not
committed; plus hand-written `tests/test_sync_in_event_loop.py`).
Fixtures in `tests/fixtures/` are trimmed real payloads.
Offline tests use pytest-httpx and assert the outgoing request shape.

## Known gaps

- Write routes (deposits, drafts, uploads, publishing) are out of scope.
- `/api/vocabularies/funders` and `/api/vocabularies/affiliations` answer no
  entries; the client sends `funders`, `awards`, `affiliations`, and
  `subjects` to their top-level routes, which do. Unknown vocabulary names
  answer 404; `/api/names` answers 403.
- `/api/records/{id}/files-archive` (all files as one zip) answers 403
  without a token and is not wrapped; `download_file()` covers each file.
- Authenticated page size 100 is implemented but unverified. The limits
  for token holders are unverified too; the `search` class applies to
  them as well.
