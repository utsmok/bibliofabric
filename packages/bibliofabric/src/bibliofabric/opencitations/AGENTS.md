# bibliofabric.opencitations: Project Guide

The OpenCitations client (`bibliofabric.opencitations`) is an async + generated-sync Python client for the
OpenCitations Index API v2, the Meta API v1, and the SPARQL endpoint of
each dataset.

## Architecture

```
OpenCitationsClient / OpenCitationsSyncClient   # _async/client.py -> _sync/client.py
 ├─ index                                             # _async/resources.py (cached_property)
 └─ meta                                              # _async/resources.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `OpenCitationsClient(BaseApiClient)`. No credentials. `default_headers` sends `Accept: application/json`; a `mailto=` constructor shortcut sets the contact address in the `User-Agent`. Exposes `index` and `meta` as cached properties. |
| `_async/resources.py` | `IndexResource` and `MetaResource`: one async method per API operation, shared `_row_params()` (require/filters/sort/output_format validation with matching `sort` parentheses, repeated parameters URL-encoded into the path; the Python parameters are `filters` and `output_format`, the wire names stay `filter` and `format`), the `_fetch_rows()`/`_fetch_count()` helpers (a JSON body that is not a list raises `APIError` with the request and response attached; counts return `int`, an empty list counts as `0`; the CSV check compares the content type case-insensitively), and `sparql()`/`sparql_text()` through `_send_sparql()` (the method is uppercased and must be `GET` or `POST`). `MetaResource.by_author()`/`by_editor()` return the works a person authored or edited. |
| `dialect.py` | Constants: the API base URL, the `index/v2` and `meta/v1` path prefixes, the two SPARQL endpoint URLs, the `__` multi-id separator, the accepted formats, the identifier scheme sets per API, and `META_MAX_PATH_CHARS` (the `/metadata/` path budget a long id list is chunked under, following the `doi` client's `/ra/` rule). |
| `ids.py` | `ParsedIdentifier(scheme, value)`, `parse_identifiers()` for the space-separated `citing`/`cited`/`id` strings, and the `normalize_*` validators that prefix a bare DOI or resolver URL, a bare ORCID iD, and a hyphenated bare ISSN when the operation accepts the scheme, and raise `ConfigurationError` for whitespace and unsupported schemes, returning the identifier percent-encoded for the URL path. `normalize_meta_ids()` splits a packed string only between identifiers it recognizes, so one identifier whose value carries `__` stays whole. |
| `csvparse.py` | `parse_csv_rows()` reads the `output_format="csv"` tables; the CSV header repeats the JSON field names, so rows validate into the same models. Internal; not exported. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `config.py` | `OpenCitationsSettings(BaseApiSettings)`, env prefix `OPENCITATIONS_`, `.env` support. Defaults: 3 requests per second (documented 180/min), concurrency 3. |
| `models/` | `Citation` (with `citing_identifiers`/`cited_identifiers` properties), `Count` (coerces the returned string to `int`), `MetadataRecord` (with `identifiers`, `authors`, `editors` properties), all `extra="allow"`, SafeStr fields where the API answers strings. The SPARQL 1.1 JSON models (`SparqlResult`, `SparqlHead`, `SparqlResults`, `SparqlBinding`, `SparqlBindingValue`) live in the core (`bibliofabric.sparql`) and are re-exported from the package. |

## Conventions

- Base URL `https://api.opencitations.net`, paths `index/v2/...` and
  `meta/v1/...`. The SPARQL endpoints live on
  `https://sparql.opencitations.net/index` and `/meta` and are called with
  absolute URLs through the same client, so they share the limiter. No
  authentication; the optional Access Token would travel in an
  `authorization` header and is not managed.
- No paging anywhere. Every operation returns the complete result; repeated
  `require`/`filter` parameters travel in the query string of the path,
  because `BaseApiClient.request` types `params` as a mapping without
  repeated keys.
- An unknown identifier answers HTTP 200. Row operations answer `[]` and
  return `[]`; `citation()` returns `None`; the count operations return
  `int` and count an empty answer list as `0`; the API answers either `[]`
  or a zero row (`[{"count": "0"}]`).
- Exports: the package re-exports the client pair, the resource pair, the
  settings class, the row models, the `ids` helpers, and the core SPARQL
  models. It does not re-export exceptions, `parse_csv_rows`, unwrappers,
  or dialect constants (N7).
- Counts arrive as strings (`{"count": "57"}`) and are coerced by `Count`.
- A JSON body that is not a list raises `APIError` with the request and
  response attached; a row that fails its model raises
  `bibliofabric.ValidationError`.
- `creation` dates can be partial (`2013`, `2013-07`); `timespan` can be
  negative (`-P1Y1M16D`); `journal_sc`/`author_sc` are `"yes"`/`"no"`
  strings. All stay strings in the models.
- The client validates identifiers and row parameters before sending; the
  API's 400 answers (plain text body) surface as `APIError`.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package
specifics: regenerate sync twins with `scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/opencitations`. To
check behavior against the real API, run the example scripts in
`packages/bibliofabric/examples/opencitations/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates
the sync twins under `tests/_sync/` before every pytest run, and they are
not committed. `tests/test_sync_in_event_loop.py` is hand-written. Tests
without I/O live directly under `tests/` and run once. Offline tests
register responses with pytest-httpx (`add_response(json=...)`) without URL
matchers and assert the outgoing shape through `httpx_mock.get_requests()`;
CSV responses register `text=` with a `text/csv` content-type header. Real
trimmed payloads live in `tests/fixtures/`, one file per registered
response.

## Known gaps

`docs/roadmap/deferred.md` lists what the package leaves out, with the
reason and the unblock condition. In short:

- The Access Token is optional, free, and does not change the rate limit.
  The client sends none.
- The `json=` transformation parameter (for example
  `json=array("; ",author)`) reshapes rows and is not exposed.
- The legacy Index API v1 and the database dumps at
  download.opencitations.net are not wrapped.
