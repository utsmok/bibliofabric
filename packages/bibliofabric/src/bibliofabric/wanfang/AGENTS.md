# bibliofabric.wanfang: Project Guide

The Wanfang client (`bibliofabric.wanfang`) is an async + generated-sync
Python client for the open search API of Wanfang Data (万方数据,
`api.wfdata.com`): Chinese journal articles, theses, and conference papers
with titles, authors, abstracts, keywords, DOIs, citation counts, and
funding. The client was written without a live AppKey: the wire behavior
beyond the keyless 401 rests on the published API reference
(`github.com/wanfangdata/wfdata-open-skills`) and the PaperSeek adapter
against the same routes. See `docs/wanfang/upstream-quirks.md`.

## Architecture

One generic framework layer (bibliofabric) plus a Wanfang-specific
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`WanfangSyncClient`,
`WorksSyncResource`):

```
WanfangClient / WanfangSyncClient     # _async/client.py -> _sync/client.py
 └─ works                             # _async/works.py -> _sync/works.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `WanfangClient(BaseApiClient)`. Requires `api_key` (raised as `ValueError` when missing); sends it as the `X-App-Key` header. Exposes `works` as a cached property. |
| `config.py` | `WanfangSettings(BaseApiSettings)`, env prefix `WANFANG_`, `.env` support, `api_key` field. Defaults: 2 requests per second, concurrency 4 (the platform publishes no rate limit; keep it low until a subscription says otherwise). |
| `dialect.py` | Constants. `WANFANG_API_BASE_URL` (`https://api.wfdata.com`), `WANFANG_SEARCH_PATH` (`openwanfang/getQuery`), `WANFANG_DOC_PATH` (`openwanfang/getDoc`), `WANFANG_MAX_PAGE_SIZE` (100), `WANFANG_WINDOW_CAP` (5000, the platform's paging window), `DEFAULT_COLLECTIONS` (`OpenPeriodicalChi`, `OpenThesis`, `OpenConference`), `DEFAULT_RETURNED_FIELDS`, and `WANFANG_DIALECT` (`start`/`rows` page paging from 0, `query_param="query"`, JSON POST bodies). |
| `_async/resources.py` | `WanfangResource[E]`: `search_method = "POST"`; `_search_params` requires `query=` (a PQ expression), maps `select=` to the `returned_fields` array and `sort=` to the nested `sort` object via `sort_request`; `_build_filter_params` maps `WanfangFilters` or a plain mapping to the `filters` array of `{field, value}`; `_default_params` supplies `collections` and `returned_fields`. `_build_batch_params` joins ids into `Id:(a OR b)` chunks. |
| `_async/works.py` | `WorksResource`: `search`/`first`/`count`/`iterate`/`collect` on `getQuery`, plus `get(id, collection=...)` on `getDoc`; `batch_size = 50` batches through the `Id` disjunction. `iterate` raises `ConfigurationError` past the 5000-record window. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `unwrapper.py` | `WanfangUnwrapper`: reads `{"documents", "num_found"}`; a missing `documents` list raises `APIError`; an empty list is a real empty result. `meta()` carries `num_found`. |
| `models/work.py` | `WanfangWork`: Pydantic v2, `extra="allow"`, snake_case fields with aliases for the wire names. A `model_validator(mode="before")` merges both wire shapes: the documented `fields` map of protobuf-wrapper values and the plain live shape with values under the resource-type key. `field_value` unwraps the wrappers (`stringValue`, `boolValue`, and so on); `_TYPED_WIRE_KEYS` keeps raw lists out of the typed fields. `work_url` builds the landing page. |
| `models/filters.py` | `WanfangFilter`/`WanfangFilters`: the `filters` array as typed models, with `to_api()`. |
| `export.py` | Registers the `as_record` adapter for `WanfangWork`: type label on `resource_type` (Periodical→article, Thesis→thesis, Conference→conference-paper, else other), authors, year, venue (journal title, meeting title, or organization plus degree), volume/issue, pages in `extra` (single numbers are not a span), lower-case DOI, ISSN, keywords, `cited_by_count`, `is_oa`, landing-page URL, and fund, language, core-journal flags, and `resource_type` in `extra`. Imported for its side effect from `__init__.py`. |

## Conventions

- Base URL `https://api.wfdata.com` (the platform's pages sometimes
  advertise `http://`; https works). One search route and one document
  route, both POST with JSON bodies.
- `query=` is required and must be a PQ expression; the client refuses to
  send a request without one.
- Deep paging past 5000 records per query raises `ConfigurationError`
  instead of returning empty pages.
- `batch_get` joins ids into `Id:(a OR b)` per chunk of 50; this syntax
  follows the published filter examples and has not been run against a
  live key.
- Fixtures in `tests/wanfang/fixtures/` carry both wire shapes: the
  documented `fields`-wrapper shape and the live plain shape, trimmed
  from the reference and PaperSeek. Tests build settings with
  `_env_file=None` and every pacing field explicit.
