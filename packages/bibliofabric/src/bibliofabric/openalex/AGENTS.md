# OpenAlex: Project guide

OpenAlex is an async + generated-sync Python client for the OpenAlex API, shipped in `bibliofabric.openalex`.

## Architecture

One generic framework layer (bibliofabric) plus an OpenAlex-specific overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`OpenAlexSyncClient`, `WorksSyncResource`, etc.):

```
OpenAlexClient / OpenAlexSyncClient   # _async/client.py -> _sync/client.py
 ├─ works/authors/.../locations/links # _async/*.py -> _sync/*.py (cached_property)
 └─ autocomplete(), rate_limit()
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `OpenAlexClient(BaseApiClient)`. Resolves credentials (explicit `api_key` > `OPENALEX_API_KEY`, explicit `mailto` > settings `mailto` into the User-Agent), picks `QueryParameterAuth` (default `?api_key=`) or `StaticTokenAuth` (`auth_scheme="bearer"`), routes `search.semantic` to the 1 req/s `"semantic"` rate class, captures `x-ratelimit-*` headers in `on_response()` (`last_rate_limit_headers`), watches `x-ratelimit-remaining`/`-reset` through the core quota header hook (credits, not requests; reset in seconds to midnight UTC, so `quota_reset_epoch` is `False`; a request window cap would be wrong), forwards `retry=` and `follow_redirects=` on `request()`, re-raises keyless 401s with an actionable message, and vetoes retries for 429s with `reason: "daily_budget"` in `_is_retryable()`. Adds `autocomplete()` and `rate_limit()` (both wrapped via `bibliofabric.validate_model`). It keeps the resolved key as the private `_api_key`, which `works.buy_content_pdf` reads. |
| `dialect.py`, `_async/dialect.py` | `OPENALEX_DIALECT` (`per_page`, `iterate_page_size=100`, `max_offset=10_000`, `cursor`, `sort`, `search`, `select`) and the base URLs (`OPENALEX_API_BASE_URL`, `OPENALEX_CONTENT_BASE_URL`). `PAID_PDF_BATCH_SIZE` is 50, the DOIs per availability request. `OpenAlexResource` serializes filters as one `filter=` with `\|`-joined OR groups (cap 100, `MAX_OR_VALUES`). It normalizes DOIs, ORCIDs, RORs, ISSNs, PMIDs, and PMCIDs; gives external ids their free `$0` singleton prefix in `item_path()` (`doi:`, `orcid:`, `ror:`, `issn:`, `pmid:`, `pmcid:`); keys records by external id in `record_keys()`; and guards basic paging (10,000-result cap, `page`+`cursor` rejected). It adds `count()` with `select=id`, `sample()`, `group_by()` -> `Page[GroupByBucket]`, and cursor-paged `iterate_group_by()`. |
| `_async/{works,authors,...,locations,links}.py` | One client per endpoint (`path`, `model`). `works.py` adds corpus controls (including on `sample()`), `search_scoped(query=...)`, `citing`, and `referenced`. `batch_get_by_doi` fetches by DOI; `batch_get(ids, field="id")` covers OpenAlex ids, and the separate `batch_get_by_openalex_id` alias is gone. The full-text helpers come from fetchpdf. `oa_pdf_urls` ranks each `pdf_url` by `is_oa`, then `publishedVersion` before `acceptedVersion` before `submittedVersion`, then `source.type == "repository"`, with ties in `best_oa_location`/`primary_location`/`locations` order; closed copies come last and none is dropped. `paid_pdf_availability(dois)` calls `batch_get(field="doi", select=id,doi,type,has_content,primary_location, batch_size=50, per_page=100)` and returns `list[PaidPdfAvailability]` with `has_content` flattened from `has_content.pdf`; it reports every record and filters no type. `buy_content_pdf(work_id, api_key=)` sends `GET content.openalex.org/works/{W}.pdf?api_key=`. It takes W-ids only, with the key from the argument or the client's resolved key. A query-scheme client rejects another key, because its `QueryParameterAuth` merges and replaces `api_key`. The call raises `APIError` when the body does not start with `%PDF`. `links.py` guards the inherited methods the upstream route cannot serve: `get`/`exists`/`batch_get`/`group_by`/`iterate_group_by`/`sample` raise `ConfigurationError` (via `unsupported_operation(use=...)`), and `search`/`count`/`iterate` require an `origin` or `target` filter because `/links` 400s otherwise. |
| `_sync/*.py` | Generated sync twins from `_async/*.py` via `scripts/unasync.py`; never edit by hand. |
| `filters.py` | Pydantic filter models (including `LocationsFilters` and `LinksFilters`); dot-notation aliases, `extra="allow"`, widened sequence/range types. Deprecated/paid filters deliberately absent. |
| `unwrapper.py` | `OpenAlexUnwrapper`: `meta.count`/`meta.next_cursor`, flattens `meta` into `Page.meta`, keeps envelope extras (e.g. `group_by` buckets). |
| `config.py` | `OpenAlexSettings(BaseApiSettings)`, env prefix `OPENALEX_`, `.env` support. Declares OpenAlex limiter defaults (`max_requests_per_second=10.0`, `max_concurrency=5`, `rate_limits={"semantic": 1.0}`) directly; `api_key` uses `repr=False`. |
| `_helpers.py` | `reconstruct_abstract` (inverted index → text), re-exported from `bibliofabric.openalex`. |
| `models/` | Pydantic v2 entity models, `extra="allow"`, SafeList/SafeStr from bibliofabric. |

## Conventions

- Base URL `https://api.openalex.org`. Auth: `api_key` query param (default) or Bearer.
- Cursor paging: `cursor=*` start, `meta.next_cursor` advance. `per_page` max 100; default 25 for `search()`, 100 for `iterate()`. Basic paging capped at `page * per_page <= 10,000`.
- Filters: `filter=k:v,k2:v2`; list/tuple/set values join with `|` (max 100); `None` and empty collections omitted; booleans lowercase; DOIs normalized.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py` and run the suite with `uv run pytest packages/bibliofabric/tests/openalex`. To verify behavior against the real API, run the example scripts in `packages/bibliofabric/examples/openalex/`.

## Testing

`tests/_async/` is the source of truth, plus hand-written `tests/test_sync_in_event_loop.py`. The root `conftest.py` generates the `tests/_sync/` copies before every pytest run; they are not committed. Tests use pytest-httpx: responses registered with `add_response(json=...)` without URLs (the `api_key` auth param breaks URL matchers); assert outgoing shape via `httpx_mock.get_requests()`. Real payload fixtures live in `tests/fixtures/`.

## Known gaps

- Filter models cover common filters; `extra="allow"` dicts cover the rest.
