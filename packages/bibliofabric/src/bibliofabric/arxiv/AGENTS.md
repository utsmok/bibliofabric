# bibliofabric.arxiv: Project Guide

bibliofabric.arxiv is an async + generated-sync Python client for the arXiv API.

## Architecture

| Path | Contents |
|---|---|
| `_async/client.py` | `ArxivClient(BaseApiClient)`: base URL, `Accept: application/atom+xml`, the `query` resource, and a keyword-only `mailto=` shortcut that feeds the `User-Agent` and wins over the `mailto` of `settings`. The `oai` cached property builds a private second-host client `_ArxivOaiClient` for `https://oaipmh.arxiv.org` (shared settings and limiter, no Atom `Accept` header) and mounts the shared core `OaiPmhResource` on `https://oaipmh.arxiv.org/oai` (`error_status=None`: arXiv answers OAI errors with HTTP 200); `aclose()` closes both hosts. The generated twin gives `ArxivSyncClient` an `oai` property returning an `OaiPmhSyncResource`. |
| `_async/query.py` | `QueryResource(Resource[ArxivEntry])` on `/api/query`: `search` (own body; `offset` is the wire `start`, `sort` one `"submitted_date:desc"` value, `ids` kw), `iterate` (id chunks of 100 through `walk_pages`), inherited `collect`/`first`, `get`/`exists` via `search(ids=[id])`, `count`; `batch_get` inherited with `_fetch_batch_chunk` and `_record_keys` (versioned + bare id) overrides; eager argument checks; HTTP 400 bodies are parsed as Atom error feeds |
| `atom.py` | `parse_feed(root)`: an already-parsed Element (from `bibliofabric.decode.decode_xml`) to plain dicts with the stdlib `xml.etree` parser; a non-feed root raises `APIError`, error feeds raise `ConfigurationError` |
| `queries.py` | `clause()`, `date_range()` (a missing bound is filled with 1991-01-01 or 2099-12-31; arXiv answers HTTP 500 for an open `*` bound), `combine()`: pure `search_query` builders |
| `unwrapper.py` | `ArxivUnwrapper` over the parsed feed dict |
| `models.py` | `ArxivEntry`, `ArxivAuthor`, `ArxivLink` (`extra="allow"`) |
| `dialect.py` | `ARXIV_*` constants (base URL, page size limits, `ARXIV_BATCH_SIZE`, `ARXIV_ITERATE_PAGE_SIZE`), `ARXIV_QUERY_DIALECT`, and `parse_sort` (aliases `submitted_date`, `updated`, `updated_date`; orders `asc`/`desc`) |
| `config.py` | `ArxivSettings` (`ARXIV_` prefix), 1/3 request per second, concurrency 1 |

`QueryResource` subclasses `Resource[ArxivEntry]`; because the API answers XML and pages by a `start` offset, it overrides the fetch layer to parse the Atom feed and builds `Page` objects itself. `iterate()` validates entry by entry instead of re-yielding a list, because the generated sync twin would otherwise trip ruff's `UP028`. With `metadataPrefix="oai_dc"` each OAI record also carries the typed `OaiRecord.dublin_core` parse from the shared core; other prefixes stay raw XML.

## Conventions

- Base URL `https://export.arxiv.org/api` for the query route; the
  OAI-PMH resource is served from the second, fixed host
  `https://oaipmh.arxiv.org/oai`.

## Upstream facts

- `/api/query` takes `search_query`, `id_list` (comma-separated), `start`, `max_results`, `sortBy` (`relevance`, `lastUpdatedDate`, `submittedDate`), and `sortOrder` (`ascending`, `descending`).
- A malformed id answers HTTP 400 with an Atom error feed whose entry `id` starts with `https://arxiv.org/api/errors` (or `http://`); an unknown well-formed id answers 200 with `totalResults` 0. `QueryResource._fetch` catches the framework `APIError` for HTTP 400 only and parses the error feed, so a malformed query raises `ConfigurationError` with the 400 response attached; every other error status re-raises untouched.
- `id_list` results do not come back in request order, so `batch_get()` maps them by versioned and base id.
- `max_results=3000` answers 3000 entries, but the documentation caps one slice at 2000 and one query at 30,000 results; the client keeps the documented caps.
- `max_results=0` answers one entry, not a bare total, so `count()` asks for one result.
- Titles carry line breaks and indentation; the parser collapses them.

## Testing

- Offline tests use real Atom fixtures in `tests/fixtures` and pytest-httpx.
- Test settings pass `_env_file=None`; the client has no credential fields.
