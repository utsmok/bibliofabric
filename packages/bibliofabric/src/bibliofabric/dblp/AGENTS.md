# bibliofabric.dblp: Project Guide

bibliofabric.dblp is an async + generated-sync Python client for the DBLP
search API (publications, persons, venues) and the per-record XML pages.

## Architecture

One generic framework layer (bibliofabric) plus a DBLP-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`DblpSyncClient`,
`PublicationsSyncResource`, `AuthorsSyncResource`, `VenuesSyncResource`,
`RecordsSyncResource`):

```
DblpClient / DblpSyncClient   # _async/client.py -> _sync/client.py
 ├─ publications                     # _async/resources.py (cached_property)
 ├─ authors
 ├─ venues
 └─ records
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DblpClient(BaseApiClient)`. No credentials; the constructor order is `settings, *, app, base_url, http_client, cache, mailto`. Base URL `https://api.dblp.org/v1/`. Attaches `app=<name>_<version>` (default `bibliofabric_<version>`, overridable via `DBLP_APP` or `app=`). `_default_headers` sends `Accept: application/json`. Exposes `publications`, `authors`, `venues`, `records` as cached properties. |
| `dialect.py` | Constants and `DBLP_DIALECT`: `query_param="q"`, offset paging with `offset_param="f"` (`page_start=0`), `page_size_param="h"` clamped to the live cap of 100 (`DBLP_MAX_PAGE_SIZE`), `iterate_page_size=100`, `count_page_size=1`, no sort, no select, no cursor. `record_key()` normalizes bare keys and `dblp.org/rec/` URLs. |
| `_async/resources.py` | `DblpSearchResource[E]` shared base: `_default_params()` pins `format=json` (the API answers XML otherwise); `get`/`exists`/`batch_get` are `unsupported_operation()` because DBLP has no single-record JSON route and no batch route. `PublicationsResource`, `AuthorsResource`, `VenuesResource` set `path` and `model`. `RecordsResource(Resource[PublicationRecord])` overrides `_item_path()` to `rec/{key}.xml` and `get()` to parse the XML body; `search`/`iterate`/`collect`/`count`/`batch_get` are `unsupported_operation()`. |
| `unwrapper.py` | `DblpUnwrapper`: hits under `result.hits.hit` (list or single object), `results()` yields each hit's `info` object, `total()` reads `hits.@total`, `meta()` carries the envelope minus the hit list (`query`, `status`, `time`, `completions`, `hits` counters). No cursor; paging runs on the `f` offset. |
| `models.py` | `Publication`, `Author`, `Venue`, `Completion` (search hits), `PublicationRecord` (XML page), `AuthorRef`, `PersonNote`. Pydantic v2, `extra="allow"`, `@`-aliases, SafeList/SafeStr/SafeInt. `Publication._unwrap_author_group` flattens `{"author": [...]}` and a single-author object; `Author._unwrap_note_group` does the same for notes. `Author.pid` reads the person id from `url`. |
| `record.py` | `parse_record(xml)` parses one `/rec/{key}.xml` page (exactly one record element) into the dict `PublicationRecord` accepts; malformed XML raises `ValidationError`. |
| `config.py` | `DblpSettings(BaseApiSettings)`, env prefix `DBLP_`, `.env` support. Defaults follow DBLP's request: 1 request per second, concurrency 1. |

## Conventions

- DBLP appends `*` to the right-most query term (prefix match); completions
  land in `Page.meta`.
- The live API serves at most 100 hits per request (`@sent` caps at 100)
  although the FAQ names 1000 as the `h` cap; the dialect clamps to 100.
- Zero hits answer 200 with `hits.@total: "0"` and no `hit` key; `Page`
  comes back empty.
- Deep offsets past the total answer `@sent: 0` without an error.
- Unknown query parameters are ignored, not rejected.
- Records exist only as XML (`/rec/{key}.xml`; `.json` 404s). An unknown
  key answers 404 with an HTML error page, mapped to `NotFoundError`.
- Every host (dblp.org and the mirrors) fronts Anubis: a client without
  the challenge cookie gets an HTML proof-of-work page (HTTP 202) instead
  of JSON, API routes included. The client does not solve challenges;
  inject a pre-warmed `http_client=` for live scripting.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/dblp`, and verify against the
real API with the scripts in `packages/bibliofabric/examples/dblp/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates
the sync twins in `tests/_sync/` before every pytest run, and they are not
committed. Tests without I/O live directly under `tests/dblp/`
(`test_models.py`) and run once; variant tests live in
`tests/dblp/_async/` (`test_request_shape.py`). Tests use pytest-httpx:
responses are registered with `add_response(json=...)` without URLs, and
the outgoing path and params are asserted through `httpx_mock.get_requests()`.
Payload builders in `tests/dblp/conftest.py` mirror the live envelope
(`envelope()`, `publ_hit()`, `author_hit()`, `venue_hit()`, and the real
`RECORD_XML`).

## Known gaps

- No loader for the XML and RDF dumps (the full corpus); the client reads
  the search API and the record pages only.
- No person home pages (`/pid/{pid}.xml`, a per-person publication dump)
  and no venue listing pages (HTML).
- The JSONP answer format (`format=jsonp`) is not wrapped; the client
  always asks for JSON.
- The completion service beyond the `completions` block of a search page
  (raw `c` entries in `Page.meta`) has no dedicated typed resource.
