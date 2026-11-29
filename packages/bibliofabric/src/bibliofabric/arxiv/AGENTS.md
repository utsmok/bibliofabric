# bibliofabric.arxiv: Project Guide

bibliofabric.arxiv is an async + generated-sync Python client for the arXiv API.

## Architecture

| Path | Contents |
|---|---|
| `_async/client.py` | `ArxivClient(BaseApiClient)`: base URL, `Accept: application/atom+xml`, the `query` resource, and a keyword-only `mailto=` shortcut that feeds the `User-Agent` and wins over the `mailto` of `settings` |
| `_async/query.py` | `QueryResource(Resource[ArxivEntry])` on `/api/query`: `search` (own body; `offset` is the wire `start`, `sort` one `"submitted_date:desc"` value, `ids` kw), `iterate` (id chunks of 100 through `walk_pages`), inherited `collect`/`first`, `get`/`exists` via `search(ids=[id])`, `count`; `batch_get` inherited with `_fetch_batch_chunk` and `_record_keys` (versioned + bare id) overrides; eager argument checks; HTTP 400 bodies are parsed as Atom error feeds |
| `atom.py` | `parse_feed()`: Atom XML to plain dicts with the stdlib `xml.etree` parser; non-XML and non-feed bodies raise `APIError`, error feeds raise `ConfigurationError` |
| `queries.py` | `clause()`, `date_range()` (a missing bound is filled with 1991-01-01 or 2099-12-31; arXiv answers HTTP 500 for an open `*` bound), `combine()`: pure `search_query` builders |
| `unwrapper.py` | `ArxivUnwrapper` over the parsed feed dict |
| `models.py` | `ArxivEntry`, `ArxivAuthor`, `ArxivLink` (`extra="allow"`) |
| `dialect.py` | `ARXIV_*` constants (base URL, page size limits, `ARXIV_BATCH_SIZE`, `ARXIV_ITERATE_PAGE_SIZE`), `ARXIV_QUERY_DIALECT`, and `parse_sort` (aliases `submitted_date`, `updated`, `updated_date`; orders `asc`/`desc`) |
| `config.py` | `ArxivSettings` (`ARXIV_` prefix), 1/3 request per second, concurrency 1 |

`QueryResource` does not subclass `Resource`: the API answers XML and pages by `start` offset, so the client parses the feed itself and builds `Page` objects. `iterate()` validates entry by entry instead of re-yielding a list, because the generated sync twin would otherwise trip ruff's `UP028`.

## Upstream facts (verified 2026-11-28)

- `/api/query` takes `search_query`, `id_list` (comma-separated), `start`, `max_results`, `sortBy` (`relevance`, `lastUpdatedDate`, `submittedDate`), and `sortOrder` (`ascending`, `descending`).
- A malformed id answers HTTP 400 with an Atom error feed whose entry `id` starts with `https://arxiv.org/api/errors` (or `http://`); an unknown well-formed id answers 200 with `totalResults` 0. `QueryClient._fetch` catches the framework `APIError` for HTTP 400 only and parses the error feed, so a malformed query raises `ConfigurationError` with the 400 response attached; every other error status re-raises untouched.
- `id_list` results do not come back in request order, so `batch_get()` maps them by versioned and base id.
- `max_results=3000` was accepted, but the documentation caps one slice at 2000 and one query at 30,000 results; the client keeps the documented caps.
- `max_results=0` answers one entry, not a bare total, so `count()` asks for one result.
- Titles carry line breaks and indentation; the parser collapses them.

## Testing

- Offline tests use real Atom fixtures in `tests/fixtures` and pytest-httpx.
- Live tests (`pytest -m live_api`) take about half a minute because of the three-second pace.
- Test settings pass `_env_file=None`; the client has no credential fields.
