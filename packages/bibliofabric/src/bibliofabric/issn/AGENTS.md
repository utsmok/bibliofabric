# bibliofabric.issn: Project Guide

bibliofabric.issn is an async + generated-sync Python client for the ISSN Portal.

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`IssnSyncClient`, `RecordsSyncResource`, `IssnLSyncResource`,
`LtwaSyncResource`; `_RecordsNodeView` and `_PortalSearchView` stay
private and keep their names):

```
IssnClient / IssnSyncClient   # _async/client.py -> _sync/client.py
 ├─ records                          # _async/resources.py -> _sync/resources.py (cached_property)
 ├─ issn_l                           # _async/resources.py -> _sync/resources.py (cached_property)
  └─ ltwa                             # _async/ltwa.py -> _sync/ltwa.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `IssnClient(BaseApiClient)`. No credentials; a keyword-only `mailto=` shortcut feeds the `User-Agent` and wins over the `mailto` of `settings`. `default_headers` sends `Accept: application/ld+json`; the HTML routes answer HTML regardless and their clients parse the body. |
| `_async/resources.py` | `RecordsResource` (a plain composer) and `IssnLResource` (`_RecordsNodeView` subclass): `get` returns the typed model with `raw` holding the node, `raw` returns the node dict, `exists` uses `GET`. `IssnLResource` accepts the ISSN-L value or a member ISSN; the Portal serves the route only under the ISSN-L value, so a member resolves through the record route (one extra request on the 404 path). `IssnLResource.batch_get` and the inherited list verbs raise `ConfigurationError` naming `client.records` via the `use=` hint of `unsupported_operation`. `RecordsResource.batch_get` raises `ConfigurationError`; its `search`, `iterate`, `collect`, `first`, `count` delegate to `_PortalSearchView`. `download_table()` streams the ISSN-L table zip with the shared atomic download and an `Accept: application/zip, */*` header; the default URL is `ISSN_L_TABLE_URL`, and a client `base_url` override redirects it. `normalize_id` validates the check digit client-side (`require_issn`), because the Portal answers invalid values with HTTP 400 and the compact spelling … |
| `_async/search.py` | `_PortalSearchView` (private) over `/search`, composed into `RecordsResource`. The Portal answers HTML only, so `search` parses the result page (`data-hits` total, one row per record), `iterate` walks pages (`page`/`page_size` params), `first` costs one page of 20, `count` reads the total. Options validate before a request: `page_size` must be one of the sizes the form serves (`SEARCH_PAGE_SIZES`, 20/30/50/100; any other value answers a page without a result list), `sort` must be a Portal field with `:asc`/`:desc` (parsed by `_util.parse_sort`), a bare string filter wraps into the criterion form, and sort flags alone are no criterion. Repeated form keys (`partner_repositories`, `media`, `category`, `iso_country`) travel as `httpx.QueryParams` pairs because `BaseApiClient.request` types `params` as a mapping. |
| `_async/ltwa.py` | `LtwaResource` over `/ltwa`: one HTML table per request, `search`/`iterate`/`collect`/`first`; `count` and `batch_get` are `unsupported_operation`. Options validate before a request (`page_size` must be one of `LTWA_PAGE_SIZES`, 20/30/50/100; `sort` takes `"word:desc"`; `languages` accepts a bare string). The page carries no total, so iteration stops on the first empty page; `iterate(limit=0)` yields nothing and sends no request, a negative limit raises. |
| `dialect.py` | Constants: base URL, JSON-LD route prefixes (`ISSN`, `ISSN-L` only; `ISSN-H` answers HTML), `SEARCH_PAGE_SIZES` and `LTWA_PAGE_SIZES` (both 20/30/50/100, the sizes the forms serve), sort values, the item-only `QueryDialect`, and the ISSN-L table path `public/issnltables.zip` with its derived `ISSN_L_TABLE_URL`. |
| `filters.py` | `is_valid_issn` (modulo 11 check digit, ASCII digits only) and `require_issn` (normalize + validate, strips URL forms including `#fragment` and `?query` suffixes, plus the printed `ISSN 0028-0836` word form). |
| `parser.py` | `parse_issn_record` and `parse_issn_l` validate one JSON-LD node via `bibliofabric.validate_model` (a non-object node raises `ValidationError`) and store the untouched node on `record.raw`. Both accept the `response` the node came from and attach it to errors. `record_issn` reads the `#ISSN` node or the `identifier` fallback and raises `ValidationError` when the record carries no ISSN value. |
| `search_parser.py` | `parse_search_page`: stdlib `html.parser` state machine over `search-results__hits-items` (`data-hits`) and `search-results__record` rows (`data-issn`, `data-issnl`, `data-issnh`, `data-cancelled-issn`, `data-medium`, `data-country`, `data-category`, `data-key-title`, "Other Medium" links; sibling links in one cell all land in `other_media`). Raises `APIError` with a body excerpt, the request, and the response when the container is missing. |
| `ltwa_parser.py` | `parse_ltwa_page`: reads `ltwa-results__table-row` rows; an empty abbreviation cell that reads `None` maps to `None`. |
| `issn_l_table.py` | Readers for the downloaded table zip: `iter_issn_to_issn_l()` yields `IssnLink(issn, issn_l, medium)` rows and `iter_issn_l_clusters()` groups by ISSN-L. The files carry a UTF-8 byte order mark, so they decode as `utf-8-sig`; blank, whitespace-only, and one-column lines are skipped. |
| `unwrapper.py` | `IssnUnwrapper`: the JSON-LD node is the item; no envelope, totals, or cursor. `item()` raises `ValidationError` for a node that is not an object. |
| `config.py` | `IssnSettings(BaseApiSettings)`, env prefix `ISSN_`, `.env` support. Defaults: 1 request per second, concurrency 2. No credential field. |
| `models/` | Pydantic v2 models, `extra="allow"`, `populate_by_name`. Hyphenated JSON keys (`hasCancelledISSN-L`) travel under snake_case aliases. `IssnRecord.identified_by` models both shapes: the clustered `#ISSN`/`#ISSN-L`/`#KeyTitle` dict and the flat cancelled node with `cancelledInFavorOf`. `IssnRecord.title` flattens `main_title` (plain string, language-tagged node, or a list of either) to one string and falls back to the key title; the raw variants travel as `title_variants` (JSON key `title`). |

## Conventions

- Base URL `https://portal.issn.org`. No authentication, no write routes.
- Record routes need the hyphenated ISSN; `require_issn` rejects bad check
  digits before a request leaves the process.
- `format` values read `medium:Print` or `medium:Online`; search rows show
  the codes `ta` (print) and `cr` (online) with their display labels.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`). Package
specifics: regenerate sync twins with `uv run python scripts/unasync.py`
and run the suite with `uv run pytest packages/bibliofabric/tests/issn`.
To check behavior against the real API, run the example scripts in
`packages/bibliofabric/examples/issn/`.

## Testing

`tests/_async/` is the source of truth (the root `conftest.py` generates the
sync copies in `tests/_sync/` before every pytest run, and they are not
committed; plus hand-written `tests/test_sync_in_event_loop.py`). Tests
without I/O live directly under `tests/` (`test_parsing.py`) and run once;
the shared settings behavior is tested in
`packages/bibliofabric/tests/test_settings_matrix.py`. Fixtures are trimmed
real payloads: seven
JSON-LD nodes, the search result markup, and LTWA table markup. pytest-httpx responses are registered without URL matchers and
the outgoing shape is asserted through `httpx_mock.get_requests()`.

## Known gaps

- The search rows are a scrape of server-rendered HTML; a Portal redesign
  breaks `_PortalSearchView`, and `parse_search_page` raises `APIError` instead
  of returning guesses.
- The Portal's `/ltwa-export` CSV route answers 502 and is
  not wrapped.
- The SRU Search API and OAI-PMH need a paid subscription; no public
  endpoint exists without credentials.
- `/resource/ISSN-H/` and the ROAD and publishers.issn.org views answer HTML
  only and are not wrapped.
