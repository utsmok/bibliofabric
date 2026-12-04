# bibliofabric.jufo: Project Guide

bibliofabric.jufo is an async + generated-sync Python client for the JUFO
publication channel REST API, the database behind the Finnish Publication
Forum (Julkaisufoorumi) classification. It wraps the v1.1 routes and the
richer v2.0 surface under `client.v2`.

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`JufoSyncClient`,
`ChannelsSyncResource`, `JournalsSyncResource`, `BookPublishersSyncResource`,
`ConferencesSyncResource`, `SyncV2Api`, `V2SearchSyncResource`,
`V2ChannelsSyncResource`):

```
JufoClient / JufoSyncClient   # _async/client.py -> _sync/client.py
 ├─ channels                         # _async/channels.py -> _sync/channels.py (cached_property)
 ├─ journals                         # _async/resources.py -> _sync/resources.py (cached_property)
 ├─ book_publishers                  # _async/resources.py -> _sync/resources.py (cached_property)
 ├─ conferences                      # _async/resources.py -> _sync/resources.py (cached_property)
 └─ v2                               # _async/v2.py -> _sync/v2.py (cached_property)
     ├─ searches                     # V2SearchResource: paged full-record search
     └─ channels                     # V2ChannelsResource: records by JUFO id
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `JufoClient(BaseApiClient)`. No credentials; a keyword-only `mailto=` shortcut feeds the `User-Agent` and wins over the `mailto` of `settings`. `_default_headers` sends `Accept: application/json`. Exposes the four v1.1 resources and the `v2` holder as cached properties. |
| `_async/resources.py` | `JufoResource[E]`: the shared guards. `_build_filter_params` rejects unknown filter keys (the API silently ignores them), validates ISSN (check digit), ISBN prefix (hyphenated), and abbreviation values, and `_search_request` rejects criterion-free searches (the upstream would answer the first 100 records of the whole database). `_search_path` rejects an empty `query`. `count` is `unsupported_operation` because the API reports no totals; `batch_size = 0`. `JufoSearchResource` adds the `get`/`exists` stubs and pins `ChannelHit`; the three type resources set `channel_type` (`tyyppi` 1/2/3) and carry the `by_issn` / `by_isbn_prefix` / `by_abbreviation` lookups, which return hit stubs. |
| `_async/channels.py` | `ChannelsResource`: the single-channel route. `_item_path` maps the normalized id to `v1.1/kanava/{id}`; `_normalize_id` accepts the digits, an `int`, and the record URL form `https://jufo-rest.csc.fi/v1.1/kanava/64592` and rejects anything else. `exists()` uses `GET` so the client reads the miss from the body: a missing id answers 404 with an empty body. `search` has no `tyyppi` default, so `ChannelFilters.channel_type` can restrict it. |
| `_async/v2.py` | The v2 surface. `V2Resource[E]` shares `JUFO_V2_DIALECT`, disables `batch_size` and `count` (the answer carries no total), rejects unknown filter keys and malformed values (the upstream ignores unknown parameters and answers bad values with an empty-bodied HTTP 500), and rejects a blank `query`, but allows a criterion-free search: match-all pages the whole database deliberately. `V2SearchResource` adds `get`/`exists` stubs pointing at `client.v2.channels` and the `by_issn`/`by_isbn_prefix`/`by_abbreviation` lookups; every hit validates into `V2Channel` because the route serves full records. `V2ChannelsResource` maps `_item_path` to `v2.0/channel/{id}`, accepts the record URL of either version in `_normalize_id`, and reads `exists()` with `GET` (the miss is a 404 with an empty body). `V2Api` is the holder exposed as `client.v2` with the `searches` and `channels` cached properties. |
| `dialect.py` | Constants: base URL, the versioned route paths (`v1.1/etsi.php`, `v1.1/kanava`, `v2.0/search`, `v2.0/channel`), the `tyyppi` values, `SEARCH_RESULT_CAP` (100), the one-shot v1.1 `QueryDialect` (no paging, sort, select; `query_param="nimi"`), and the v2 `JUFO_V2_DIALECT` (`_size` with a 100 cap, default and iterate size 10/100; `_from` offset; `query_param="name"`). |
| `filters.py` | `require_issn` (normalizes through the core `normalize_issn`, then rejects a wrong ISO 3297 check digit), `require_isbn_prefix` (digits and hyphens, at least one hyphen; never reformats), `require_abbreviation`, `require_modified_date` (a `YYYY-MM-DD` check for the v2 modified bounds), the four v1.1 filter models, and `V2SearchFilters` (`name`, `title`, `issn`, `isbn_prefix` as `isbn`, `abbreviation` as `abbr`, `channel_type` as `type` with the values `series`/`bookpublisher`/`conference`, `min_modified`, `max_modified`). All models use `extra="forbid"` because unknown keys are silently ignored upstream. |
| `unwrapper.py` | `JufoUnwrapper`: both routes answer a bare JSON array. `results` returns it, `item` returns the one record (`[]` raises `NotFoundError`, more than one raises `APIError`), `total`/`next_cursor`/`meta` return `None`/`None`/`{}`. |
| `dump.py` | `iter_dump_records(source)`: pure sync reader (no async twin, like `ror/dump.py`) that streams the nightly `massa.json.zip` as validated `Channel` records from a path or an open binary file object. It picks the single `.json` member (`var/www/files/v1.1/massa.json`) and raises `ConfigurationError` for a zip without exactly one, a non-array member, a missing separator between records, or a truncated member; record validation goes through the core `validate_model` (raises `ValidationError`). |
| `models/channel.py` | `ChannelHit` (`Jufo_ID`, `Link`, `Name`, `Type`) and `Channel` (every field of the single-channel route, declared as the model's union with the nightly dump). All wire fields are JSON strings; the `EmptyNone*` annotated types map the empty string to `None` and let Pydantic coerce `"2"` into `int` and `"1"` into `bool`. `isbn_prefixes` splits the semicolon-joined ISBN roots; `level_history` parses `Jufo_history` (`2012:3;2013:3;...`). |
| `models/channel_v2.py` | `V2Channel`, the model for every v2 route, plus `IdentifiedObject` (id and localized labels), `V2External`, `V2License`, and `V2OAInfo`. Built from live v2.0 answers; `extra="ignore"` because the upstream adds fields between minor versions. Before-validators normalize the documented wire variants: an empty list on an identified object becomes `None`, a `null` collection becomes an empty one, `isbn` accepts the v2.0 semicolon-joined string and the v2.1 array, and `level_history` maps year strings to `{year: level}` with `None` for the empty string. Every field but `jufo_id` and `title` defaults, because a live record can omit a key entirely. |
| `config.py` | `JufoSettings(BaseApiSettings)`, env prefix `JUFO_`, `.env` support. Defaults: 2 requests per second, concurrency 2. No credential field. |

## Conventions

- Base URL `https://jufo-rest.csc.fi`; each route path carries its version
  prefix (`v1.1/etsi.php`, `v1.1/kanava`, `v2.0/search`, `v2.0/channel`).
  No authentication, no write routes.
- The v1.1 search route (`etsi.php`) returns hit stubs only; full records
  come from `client.channels.get(id)`. No method hides that second request.
  The v2 search returns full records, so `client.v2.searches` has no stub
  step.
- The v1.1 API pages nothing: one search, one page, at most 100 hits, no
  total. `iterate()` sends exactly one request and stops. The v2 routes
  page with `_size`/`_from`; the server clamps `_size` at 100, answers
  carry no total, `count()` is disabled, and `iterate()` walks offset
  pages until an empty page.
- Every v1.1 search needs at least one criterion (a `query` or a filter);
  otherwise the request would dump the first 100 records of the whole
  database, so the client raises before sending. v2 allows a criterion-free
  search because the route pages.
- The upstream silently ignores unknown query parameters on both versions
  and answers malformed values on v2 with an empty-bodied HTTP 500, so the
  resource bases reject unknown filter keys and validate every value
  before sending.
- v2 quirks the client absorbs: `name` and `title` are two different
  filters; the record `type.id` reads `Series`/`Book publisher`/`Conference`
  while the filter takes lowercase `series`/`bookpublisher`/`conference`;
  `isbn` arrives as a semicolon-joined string (the wiki describes a v2.1
  array); old records omit keys entirely and serve `null` collections;
  level 0 still arrives as `0` although a v2.1 note claims nulls.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`). Package
specifics: regenerate sync twins with `uv run python scripts/unasync.py`
and run the suite with `uv run pytest packages/bibliofabric/tests/jufo`.
To check behavior against the real API, run the example scripts in
`packages/bibliofabric/examples/jufo/`.

## Testing

`tests/_async/` is the source of truth (the root `conftest.py` generates the
sync copies in `tests/_sync/` before every pytest run, and they are not
committed; plus hand-written `tests/test_sync_in_event_loop.py`). Tests
without I/O live directly under `tests/` and run once; the shared settings
behavior is tested in
`packages/bibliofabric/tests/test_settings_matrix.py`. Fixtures are trimmed
real payloads: three v1.1 channel records (journal, book publisher,
conference) and two search-hit arrays, plus three v2 channel records
(series `89817`, book publisher `5000`, conference `58044`) and one v2
hit array, captured from `/v2.0/` on 2026-12-04. The dump fixture
`fixtures/massa_first200.json.zip` holds the first 200 records of the real
nightly `massa.json.zip` (downloaded 2026-11-30); the reader tests in
`test_dump_reader.py` are pure and live directly under `tests/`, building
tiny zips in `tmp_path` for the wrapper paths. The v2 tests live in
`test_v2_parsing.py` and `test_v2_request_shape.py` under `_async/`.
pytest-httpx responses are
registered without
URL matchers and the outgoing shape is asserted through
`httpx_mock.get_requests()`.

## Known gaps

- The nightly `virta-additions-massa.json.zip` dump is not wrapped (its
  records carry only Virta addition metadata, a different schema).
- The client targets `/v2.0/`; a dedicated v2.1 target waits for an
  upstream contract (see `docs/roadmap/deferred.md`).
- The search cap of 100 hits is undocumented upstream and unfixable from
  the client; broad name searches can use the nightly dump instead
  (`iter_dump_records`) or the paged v2 search.
