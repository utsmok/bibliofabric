# bibliofabric.yiigle: Project Guide

The Yiigle client (`bibliofabric.yiigle`) is an async + generated-sync
Python client for the Yiigle full-text platform
(中华医学期刊全文数据库, `https://www.yiigle.com`), the article platform of
the Chinese Medical Association's journal family: Chinese medical journals
with titles, authors, abstracts, keywords, DOIs, and Yiigle citation
counts.

## Architecture

One generic framework layer (bibliofabric) plus a Yiigle-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`YiigleSyncClient`,
`WorksSyncResource`, `SyncYiigleFacets`):

```
YiigleClient / YiigleSyncClient     # _async/client.py -> _sync/client.py
 └─ works                           # _async/works.py -> _sync/works.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `YiigleClient(BaseApiClient)`. No credentials. Exposes `works` as a cached property. |
| `dialect.py` | Constants. `YIIGLE_API_BASE_URL` (`https://www.yiigle.com`), `YIIGLE_SEARCH_PATH` (`apiVue/search/searchList`), `YIIGLE_MAX_PAGE_SIZE` (100, the verified bound), and `YIIGLE_DIALECT` (`page`/`pageSize` page paging from 1, `query_param="queryString"`, no sort, no select, no cursor). |
| `terms.py` | `search_terms` reduces a Boolean query to the words the engine can AND: first alternative per group, `NOT` branches dropped, bare words kept; raises `ValueError` when nothing remains. |
| `_async/resources.py` | `YiigleResource[E]`: `search_method = "POST"`; `_search_params` requires `query=`, reduces it, and refuses `filters=` (unknown body keys are silently dropped); `_build_search_body` pins `searchType: "pt"`, `isAggregations: "N"`, and mirrors `queryString` into `searchText`, all overridable through `params=`. |
| `_async/works.py` | `WorksResource`: one route, `search`/`first`/`count`/`iterate`/`collect`, plus `facets()`, which asks the same route with `isAggregations: "Y"` and validates the term-count maps into `YiigleFacets` (a `RootModel`). `get` and `exists` are `unsupported_operation` stubs; `batch_size = 0` disables `batch_get`. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `unwrapper.py` | `YiigleUnwrapper`: reads `{"code", "data": {"result": {"searchTotal", "infos"}}}`; a `code` other than 200 raises `APIError` with the message; a missing result object or `infos` list raises `APIError`; an empty `infos` list is a real empty result. |
| `config.py` | `YiigleSettings(BaseApiSettings)`, env prefix `YIIGLE_`, `.env` support. Defaults: 1 request per second, concurrency 2, because the platform publishes no rate limit. |
| `export.py` | Registers the `as_record` adapter for `YiigleArticle`: title, authors, year, venue, volume/issue/pages, lower-case DOI, landing-page URL, ISSN (unset for `null` and the literal `"None"` string), abstract, keywords, citation count, and document type, column, access mode, English fields, impact factor, and read/download counters in `extra`. Imported for its side effect from `__init__.py`. |
| `models/` | `YiigleArticle`: Pydantic v2, `extra="allow"`, snake_case fields with aliases for the wire names (`artId`→`id`, `artTitle`→`title`, `journalCn`→`journal`, and so on). Titles and abstracts keep the light HTML of the wire. `landing_url` prefers the wire `artUrl` and falls back to the `rs.yiigle.com/cmaid/{id}` pattern. |

## Conventions

- Base URL `https://www.yiigle.com`. No authentication. One POST route
  serves everything.
- The engine ANDs words; Boolean operators do not exist upstream, so the
  client reduces the query instead of forwarding syntax the engine would
  search as words.
- No record route, no id filter, no batching. `get`/`exists`/`batch_get`
  raise `ConfigurationError` without a request.
- A `code` that is not 200, or an envelope without `data.result.infos`,
  raises `APIError`.
- Fixtures in `tests/yiigle/fixtures/` are trimmed from live answers
  (2026-12-12). Tests build settings with `_env_file=None` and every
  pacing field explicit.
