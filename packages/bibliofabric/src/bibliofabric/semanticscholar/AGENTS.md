# bibliofabric.semanticscholar: Project Guide

bibliofabric.semanticscholar is an async + generated-sync Python client for the
Semantic Scholar Academic Graph, Recommendations, and Datasets APIs.

## Architecture

One generic framework layer (bibliofabric) plus a Semantic Scholar
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/`
twins (`SemanticScholarSyncClient`, `PapersSyncResource`,
`AuthorsSyncResource`, and so on):

```
SemanticScholarClient / SemanticScholarSyncClient
 ├─ papers            # _async/papers.py -> _sync/papers.py (cached_property)
 ├─ authors           # _async/authors.py -> _sync/authors.py (cached_property)
 ├─ recommendations   # own base URL /recommendations/v1
 ├─ datasets          # own base URL /datasets/v1
 ├─ snippets          # /snippet/search, needs a key upstream
 └─ patents           # /patent routes
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `SemanticScholarClient(BaseApiClient)`. Base URL is the graph API; recommendations and datasets pass absolute URLs. An auth strategy sends `x-api-key` when the settings carry a non-blank key. The constructor takes keyword shortcuts `api_key=` and `mailto=`; an explicit value overrides the settings entry (`mailto` applies through `settings.model_copy`). |
| `dialect.py` | Constants: the three base URLs, `SEMANTICSCHOLAR_DIALECT` (`limit` page size up to 100, `offset` paging capped at 9900, `query` param, `fields` select), the search window cap (`SEARCH_WINDOW_MAX`, `offset + page size` must stay below 10,000), batch limits (500 papers, 1000 authors), bulk-search limit (1000). |
| `_async/resources.py` | `SemanticScholarResource[E]`: ids travel verbatim, `exists()` uses `GET` (the gateway answers `HEAD` with 405), `id_field` names the batch key field, `_fetch_batch_chunk()` POSTs `{path}/batch` with the ids in the body and decodes the bare array via `batch_records()`. HTTP 413, or a 400 whose message names the size cap, splits the chunk in two and asks again down to single ids. A 400 `no valid paper ids given` yields no records for the chunk (one debug log line). `fetch_list_page()` reads the `{data, next, offset}` envelopes of the sub-list routes (`select`/`page_size` map to `fields`/`limit`), `_search_params()` rejects a search window whose `offset + page size` reaches 10,000 and names the bulk token route as the alternative, and `batch_records()` raises `APIError` when a batch POST answers without an array. |
| `_async/papers.py` | `PapersResource`. `search()` pages `/paper/search` with `select=`/`page_size`. `batch_get()` (inherited) POSTs `{path}/batch` chunked at 500 via `_batch_chunk_cap()`, or at 400 when the call names `embedding.specter_v2` (`_batch_chunk_size()`); blank ids are rejected, nulls dropped, results keyed by requested id, `retry=True`. `bulk_search(filters, *, query, select, token, params)`/`bulk_iterate(filters, *, query, select, limit)` page by token (a repeated token raises `APIError`; `limit` below 0 raises `ConfigurationError` and `0` sends no request). `iterate()`/`collect()` default to the bulk tokens and take `via="bulk"|"search"`; `first()` reads the relevance route with `page_size=1` and rejects a cursor; `citations`, `references`, `authors` are offset-paged pages. `normalize_paper_id()` turns a DOI resolver URL (`https://doi.org/...`, `dx.doi.org`) into the `DOI:` form, `strip_site_url()` reduces a semanticscholar.org paper or author URL to its trailing id, and both apply everywhere through `normalize_id()`; every other id stays verbatim (a bare DOI stays bare; the API accepts it). |
| `_async/authors.py` | `AuthorsResource`. `search()` pages `/author/search`; `papers()` page; `batch_get()` POST chunked at 1000, ids normalized like `get()` (site URLs unwrapped), blank ids rejected, nulls dropped, results keyed by requested author id; an author `select` that names `aliases` raises `ConfigurationError` before any request. |
| `_async/recommendations.py` | `RecommendationsResource`: `for_paper()` GET and `for_list()` POST (`retry=True`) against `/recommendations/v1` (constructor takes `recommendations_base_url=`); both read `recommendedPapers`, take `select`/`page_size`, and a body without that key raises `APIError`. |
| `_async/datasets.py` | `DatasetsResource` against `/datasets/v1` (constructor takes `datasets_base_url=`): `releases()` (plain string array), `release(id)` (`latest` is an id, there is no `latest()` method), `dataset()` (key-gated), `diffs()` (key-gated). |
| `_async/snippets.py` | `SnippetsResource.search()` on `/snippet/search` (key-gated upstream), `select`/`page_size`. |
| `_async/patents.py` | `PatentsResource[Patent]`: `path = "patent"`, `id_field = "ucid"`, `batch_size = 0` (so `batch_get` refuses), `_search_path` returns `patent/search`; `search()` requires `query=`; `outbound_citations(paper_id)` pages via `fetch_list_page()` and returns `Page[Patent]`. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `filters.py` | `PaperSearchFilters` with `extra="allow"`; each criterion becomes its own query parameter. |
| `unwrapper.py` | `SemanticScholarUnwrapper`: `data`/`matches`/`recommendedPapers` result lists, `total`, `next` offset or bulk `token` as the cursor, and the envelope minus the results as `Page.meta`. |
| `config.py` | `SemanticScholarSettings(BaseApiSettings)`, env prefix `SEMANTICSCHOLAR_`, optional `api_key` (`SecretStr`), defaults 1 request per second and concurrency 1. Not re-exported from the package root; import from `bibliofabric.semanticscholar.config`. |
| `models/` | Pydantic v2 models (`Paper`, `Author`, `Citation`, `Reference`, `SnippetMatch`, `Patent`, `Release`, and their parts) built from a shared `_MODEL_CONFIG` (`extra="allow"`, `populate_by_name`), SafeList/SafeStr from bibliofabric. Fields are snake_case (`paper_id`, `citation_count`, `filing_date` as `datetime.date`) with the API's camelCase wire names as aliases; `Paper.doi` is a property over `external_ids.doi`. `PatentCitations` was removed with the batch-envelope route. |

## Conventions

- Base URLs: `https://api.semanticscholar.org/graph/v1`,
  `/recommendations/v1`, `/datasets/v1`.
- Optional key, sent as the `x-api-key` header by an auth strategy; a key
  that is blank after trimming counts as no key. Published limits: 1000
  req/s shared for the anonymous pool, 1 req/s guaranteed per key. The
  client defaults to 1 req/s, concurrency 1.
- The shared pool throttles unevenly; any keyless request can answer 429.
  429 maps to `bibliofabric.RateLimitError` in the framework.
- Batch POSTs (`batch_get`) are reads, sent with `retry=True`; the ids go
  in the POST body and `fields` is a query parameter; responses are bare
  arrays with `null` placeholders that the clients drop. `batch_get()`
  returns a dict keyed by the requested id. A non-array body raises
  `APIError`.
- Key-gated fields (`embedding`, `openAccessDoi`, author
  `externalIds`/`papers`) answer HTTP 400 keyless; the client sends them
  and lets the API decide.
- Paper ids travel verbatim (colons and slashes included); never normalize.
  The two exceptions, applied through `normalize_id()` on every id-taking
  method: `PapersResource.normalize_paper_id()` maps DOI resolver URLs to the
  `DOI:` prefix (a bare DOI is accepted by the API and stays bare), and
  `strip_site_url()` reduces a semanticscholar.org paper or author URL to
  its trailing id. `URL:`-prefixed ids are never unwrapped.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py` and run the
suite with `uv run pytest packages/bibliofabric/tests/semanticscholar`.
To check behavior against the real API, run the example scripts in
`packages/bibliofabric/examples/semanticscholar/`.

## Testing

`tests/_async/` is the source of truth. The root `conftest.py` generates
the `tests/_sync/` twins before every pytest run, and they are not
committed; `tests/test_sync_in_event_loop.py` is hand-written. Shared
settings behavior is tested in
`packages/bibliofabric/tests/test_settings_matrix.py`. Tests use pytest-httpx: responses are registered
with `add_response(json=...)` without URLs, and the outgoing shape is
asserted through `httpx_mock.get_requests()`. Real payload fixtures live
in `tests/fixtures/`, trimmed from real API responses
(a few envelopes that the shared pool never serves are built from the published
spec and marked in `docs/semanticscholar/upstream-quirks.md`).

## Known gaps

- The relevance-search route (`/paper/search`) answers 200 keyless with
  `{total, offset, next, data}` (totals in the millions); the offline
  fixtures still stand in for
  the automated suite because the shared pool 429s under load.
- `URL:` and `PubMedCentral:` paper ids and the patent search routes
  rarely get through the shared pool keyless; they are implemented per
  the published spec.
- Dataset file downloads are plain HTTP against pre-signed URLs and are
  not wrapped.
