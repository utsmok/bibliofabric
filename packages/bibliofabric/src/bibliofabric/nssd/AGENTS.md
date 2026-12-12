# bibliofabric.nssd: Project Guide

The NSSD client (`bibliofabric.nssd`) is an async + generated-sync Python
client for the National Social Sciences Database
(国家哲学社会科学文献中心, `https://www.ncpssd.cn`), the portal of the
National Philosophy and Social Science Documentation Center: Chinese social
sciences and humanities literature with titles, authors, abstracts, and
subject terms.

## Architecture

One generic framework layer (bibliofabric) plus an NSSD-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`NssdSyncClient`,
`WorksSyncResource`):

```
NssdClient / NssdSyncClient     # _async/client.py -> _sync/client.py
 └─ works                       # _async/works.py -> _sync/works.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `NssdClient(BaseApiClient)`. No credentials. Exposes `works` as a cached property. |
| `dialect.py` | Constants. `NSSD_API_BASE_URL` (`https://www.ncpssd.cn`), `NSSD_SEARCH_PATH` (`searchHandler/search`), `NSSD_MAX_PAGE_SIZE` (200, the verified bound), and `NSSD_DIALECT` (`pageNum`/`pageSize` page paging from 1, `query_param="search"`, no sort, no select, no cursor). |
| `expression.py` | `search_expression` turns a plain Boolean query into the field-coded expression (`(IKTE="t" OR IKST="t" OR IKSE="t")` groups, `AND`/`OR`/`NOT`, parentheses, quoted phrases); `is_expression` detects a hand-written expression, which passes through. Raises `ValueError` for queries with no searchable terms. |
| `_async/resources.py` | `NssdResource[E]`: `_search_params` requires `query=`, codes it, and refuses `filters=` (the route has no filter fields and silently drops unknown form fields); `_search_request` sends the form-encoded POST (`data=`, `Content-Type: application/x-www-form-urlencoded; charset=UTF-8`) that the framework default (JSON body) does not produce. |
| `_async/works.py` | `WorksResource`: one route, `search`/`first`/`count`/`iterate`/`collect`. `get` and `exists` are `unsupported_operation` stubs; `batch_size = 0` disables `batch_get` (no id filter exists). |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `unwrapper.py` | `NssdUnwrapper`: reads `{"data": {"total", "rows"}}`; a missing `data` object or `rows` list raises `APIError`; an empty `rows` list is a real empty result; `meta()` returns the envelope without the rows. |
| `config.py` | `NssdSettings(BaseApiSettings)`, env prefix `NSSD_`, `.env` support. Defaults: 1 request per second, concurrency 2, because the portal publishes no rate limit and its terms forbid bulk downloading. |
| `export.py` | Registers the `as_record` adapter for `NssdArticle`: title, authors without affiliation brackets, year, venue, volume/issue/pages, lower-case DOI, landing-page URL, ISSN (dropped when it is really the ISBN of a 集刊 row), abstract, subject terms, and institutions, funding, and English fields in `extra`. The `type` label maps on the substring (期刊→article, 学位→thesis, 会议→conference-paper, 古籍/图书→book). Imported for its side effect from `__init__.py`. |
| `models/` | `NssdArticle`: Pydantic v2, `extra="allow"`, snake_case fields with aliases for the wire names (`cbw_name`→`journal`, `num`→`issue`, `remark`→`abstract`, and so on). The `authors` property strips bracketed affiliations; `url` builds the landing page. |

## Conventions

- Base URL `https://www.ncpssd.cn`. No authentication. One POST route
  serves everything.
- The endpoint needs field-coded expressions; plain words answer a valid
  `total: 0` envelope, never an error, so the client codes every query.
- `sort=` is never sent: an unknown value would silently answer zero rows.
- No record route, no id filter, no batching. `get`/`exists`/`batch_get`
  raise `ConfigurationError` without a request.
- A body that is not JSON, or an envelope without `data.rows`, raises
  `APIError`.
- Fixtures in `tests/nssd/fixtures/` are trimmed from live answers
  (2026-12-12). Tests build settings with `_env_file=None` and every
  pacing field explicit.
