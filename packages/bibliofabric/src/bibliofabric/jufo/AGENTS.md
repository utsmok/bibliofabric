# bibliofabric.jufo: Project Guide

bibliofabric.jufo is an async + generated-sync Python client for the JUFO
publication channel REST API v1.1, the database behind the Finnish
Publication Forum (Julkaisufoorumi) classification.

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`JufoSyncClient`,
`ChannelsSyncResource`, `JournalsSyncResource`, `BookPublishersSyncResource`,
`ConferencesSyncResource`):

```
JufoClient / JufoSyncClient   # _async/client.py -> _sync/client.py
 ├─ channels                         # _async/channels.py -> _sync/channels.py (cached_property)
 ├─ journals                         # _async/resources.py -> _sync/resources.py (cached_property)
 ├─ book_publishers                  # _async/resources.py -> _sync/resources.py (cached_property)
 └─ conferences                      # _async/resources.py -> _sync/resources.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `JufoClient(BaseApiClient)`. No credentials; a keyword-only `mailto=` shortcut feeds the `User-Agent` and wins over the `mailto` of `settings`. `_default_headers` sends `Accept: application/json`. Exposes the four resources as cached properties. |
| `_async/resources.py` | `JufoResource[E]`: the shared guards. `_build_filter_params` rejects unknown filter keys (the API silently ignores them), validates ISSN (check digit), ISBN prefix (hyphenated), and abbreviation values, and `_search_request` rejects criterion-free searches (the upstream would answer the first 100 records of the whole database). `_search_path` rejects an empty `query`. `count` is `unsupported_operation` because the API reports no totals; `batch_size = 0`. `JufoSearchResource` adds the `get`/`exists` stubs and pins `ChannelHit`; the three type resources set `channel_type` (`tyyppi` 1/2/3) and carry the `by_issn` / `by_isbn_prefix` / `by_abbreviation` lookups, which return hit stubs. |
| `_async/channels.py` | `ChannelsResource`: the single-channel route. `_item_path` maps the normalized id to `kanava/{id}`; `_normalize_id` accepts the digits, an `int`, and the record URL form `https://jufo-rest.csc.fi/v1.1/kanava/64592` and rejects anything else. `exists()` uses `GET` so the client reads the miss from the body: a missing id answers 404 with an empty body. `search` has no `tyyppi` default, so `ChannelFilters.channel_type` can restrict it. |
| `dialect.py` | Constants: base URL, `ETSI_PATH`, `KANAVA_PATH`, the `tyyppi` values, `SEARCH_RESULT_CAP` (100), and the one-shot `QueryDialect` (no paging, sort, select; `query_param="nimi"`). |
| `filters.py` | `require_issn` (normalizes through the core `normalize_issn`, then rejects a wrong ISO 3297 check digit), `require_isbn_prefix` (digits and hyphens, at least one hyphen; never reformats), `require_abbreviation`, and the four filter models. All models use `extra="forbid"` because unknown keys are silently ignored upstream. |
| `unwrapper.py` | `JufoUnwrapper`: both routes answer a bare JSON array. `results` returns it, `item` returns the one record (`[]` raises `NotFoundError`, more than one raises `APIError`), `total`/`next_cursor`/`meta` return `None`/`None`/`{}`. |
| `dump.py` | `iter_dump_records(source)`: pure sync reader (no async twin, like `ror/dump.py`) that streams the nightly `massa.json.zip` as validated `Channel` records from a path or an open binary file object. It picks the single `.json` member (`var/www/files/v1.1/massa.json`) and raises `ConfigurationError` for a zip without exactly one, a non-array member, a missing separator between records, or a truncated member; record validation goes through the core `validate_model` (raises `ValidationError`). |
| `models/channel.py` | `ChannelHit` (`Jufo_ID`, `Link`, `Name`, `Type`) and `Channel` (every field of the single-channel route, declared as the model's union with the nightly dump). All wire fields are JSON strings; the `EmptyNone*` annotated types map the empty string to `None` and let Pydantic coerce `"2"` into `int` and `"1"` into `bool`. `isbn_prefixes` splits the semicolon-joined ISBN roots; `level_history` parses `Jufo_history` (`2012:3;2013:3;...`). |
| `config.py` | `JufoSettings(BaseApiSettings)`, env prefix `JUFO_`, `.env` support. Defaults: 2 requests per second, concurrency 2. No credential field. |

## Conventions

- Base URL `https://jufo-rest.csc.fi/v1.1`. No authentication, no write routes.
- The search route (`etsi.php`) returns hit stubs only; full records come
  from `client.channels.get(id)`. No method hides that second request.
- The API pages nothing: one search, one page, at most 100 hits, no total.
  `iterate()` sends exactly one request and stops.
- Every search needs at least one criterion (a `query` or a filter);
  otherwise the request would dump the first 100 records of the whole
  database upstream, so the client raises before sending.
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
real payloads: three channel records (journal, book publisher, conference)
and two search-hit arrays. The dump fixture
`fixtures/massa_first200.json.zip` holds the first 200 records of the real
nightly `massa.json.zip` (downloaded 2026-11-30); the reader tests in
`test_dump_reader.py` are pure and live directly under `tests/`, building
tiny zips in `tmp_path` for the wrapper paths. pytest-httpx responses are
registered without
URL matchers and the outgoing shape is asserted through
`httpx_mock.get_requests()`.

## Known gaps

- The nightly `virta-additions-massa.json.zip` dump is not wrapped (its
  records carry only Virta addition metadata, a different schema).
- The v2 API (`/v2.0/search`, `/v2.0/channel/{id}`; OpenSearch paging,
  localized labels, license and open-access fields) is not wrapped.
- The search cap of 100 hits is undocumented upstream and unfixable from
  the client; broad name searches can use the nightly dump instead
  (`iter_dump_records`).
