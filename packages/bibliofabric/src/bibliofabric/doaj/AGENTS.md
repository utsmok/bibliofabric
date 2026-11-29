# bibliofabric.doaj: Project Guide

bibliofabric.doaj is an async + generated-sync Python client for the DOAJ (Directory of Open Access Journals) API v4.

## Architecture

One generic framework layer (bibliofabric) plus a DOAJ-specific overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`DoajSyncClient`, `JournalsSyncResource`, `ArticlesSyncResource`):

```
DoajClient / DoajSyncClient   # _async/client.py -> _sync/client.py
 ├─ journals                         # _async/journals.py -> _sync/journals.py (cached_property)
 └─ articles                         # _async/articles.py -> _sync/articles.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DoajClient(BaseApiClient)`. No credentials; a keyword-only `mailto=` shortcut feeds the `User-Agent` and wins over the `mailto` of `settings`. Base URL `https://doaj.org/api/v4`. `default_headers` sends `Accept: application/json`. Exposes `journals` and `articles` as cached properties. |
| `dialect.py` | Constants and `DOAJ_DIALECT`: `page` from 1, `pageSize` clamped to 50 (default 10), `max_offset` 999, the window rule `(page - 1) * pageSize + pageSize <= 1000` (`DOAJ_MAX_RECORDS`), `sort` supported, no query parameter (the query lives in the path), no cursor, no select, plus `DOAJ_JOURNAL_CSV_URL` for the public journal CSV. |
| `_async/base.py` | `DoajResource[E]`: `search_path()` encodes the query into the path (`/search/journals/{query}`, match-all `*` when absent, blank after strip raises `ConfigurationError`), `get_by_id()` wraps the record routes and rejects a non-object body; it accepts a `doaj.org` URL (last path segment is taken) and raises `ConfigurationError` naming `get()` for an ISSN or a DOI, which are not record ids. `batch_get()` raises `ConfigurationError` naming `get_by_id()` because DOAJ has no multi-id route. `exists()` runs the search route because there is no id route. |
| `_async/journals.py` | `JournalsResource[Journal]`. `get(issn)` searches `issn:<normalized>` and raises `NotFoundError` on zero results; `select=` raises `ConfigurationError` (DOAJ has none). `download_csv()` streams the public CSV export through `BaseApiClient.download()`. |
| `_async/articles.py` | `ArticlesResource[Article]`. `get(doi)` searches `doi:<quoted>` and raises `NotFoundError` on zero results; `select=` raises `ConfigurationError`. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `filters.py` | `issn_query()` and `doi_query()` build the fielded clauses; both normalize through `bibliofabric.ids`, accept ISSN/DOI URLs, reject values without the identifier shape, and `doi_query()` quotes Lucene special characters. `issn_query()` also accepts the printed `ISSN 1234-5678` word form and the public `doaj.org/toc/{issn}` journal URL. |
| `journal_csv.py` | `iter_journal_csv()` reads the downloaded CSV row by row into dicts keyed by the header; short rows are padded and cells past the header are dropped. |
| `unwrapper.py` | `DoajUnwrapper`: `results`, `total`, and the envelope rest into `Page.meta`. Pages carry `next`/`prev` as URLs, so there is no cursor. |
| `config.py` | `DoajSettings(BaseApiSettings)`, env prefix `DOAJ_`, `.env` support, `get_settings()` cached. Defaults: 1 request per second, concurrency 2 (DOAJ documents a limit of 2 per second with bursts of 5). |
| `models/` | Pydantic v2 models (`Journal`, `Article`, and their `bibjson` parts), `extra="allow"`, SafeList/SafeStr from bibliofabric. |

## Conventions

- Every read goes through a search route; DOAJ has no listing route. One query reaches at most 1000 records (`(page - 1) * pageSize + pageSize <= 1000`); the client raises `ConfigurationError` beyond that.
- `pageSize` values above 50 are clamped by the API itself; the dialect already caps the parameter at 50.
- A query that matches nothing answers 200 with `total: 0`; `get()` turns that into `NotFoundError`.
- Rejected queries (bad sort field, wildcards, fuzzy or regex syntax) answer 400 and raise `APIError`.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/doaj`, and run the live tests with `uv run pytest -m live_api packages/bibliofabric/tests/doaj` (no credentials needed).

## Testing

`tests/_async/` is the source of truth (sync twin generated in `tests/_sync/`, plus hand-written `tests/test_sync_in_event_loop.py`). Tests without I/O live directly under `tests/` and run once (`test_models.py`, `test_queries.py`, `test_settings.py`). Tests use pytest-httpx: responses are registered with `add_response(json=...)` without URLs, and the outgoing path (query in the path, asserted percent-encoded through `last_path()`) and params are asserted through `httpx_mock.get_requests()`. Real payload fixtures live in `tests/fixtures/`. `tests/_async/test_live_api.py` (and `_sync`) carries the `live_api` marker and hits the real search routes.

## Known gaps

- The API serves at most 1000 records per query. `journals.download_csv()` fetches the public CSV export of every journal (`https://doaj.org/csv`, a 307 to S3); `journal_csv.iter_journal_csv()` reads it. The full journal and article dumps need an access grant (401 without it) and are not read.
- Applications search (`/api/v4/search/applications/`) needs an admin API key and is not wrapped.
- Write routes (article and application CRUD, bulk uploads, journal management) need an admin key and are not wrapped.
- Wildcards, fuzzy (`~`), regex, and proximity syntax are disabled by DOAJ; a query using them answers 400.
