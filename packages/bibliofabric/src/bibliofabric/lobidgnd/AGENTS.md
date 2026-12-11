# bibliofabric.lobidgnd: Project Guide

bibliofabric.lobidgnd is an async + generated-sync Python client for the
lobid-gnd API (the linked-data service of the GND authority file at
`https://lobid.org/gnd`), including its reconciliation endpoint.

## Architecture

One generic framework layer (bibliofabric) plus a lobid-gnd overlay. Async
I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
LobidGndClient / LobidGndSyncClient
 ├─ authorities   # /search (q, filter, from, size, sort, format) + /{id}.json
 └─ reconcile     # GET /reconcile manifest + POST /reconcile queries
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `LobidGndClient(BaseApiClient)`. No credentials; the constructor takes keyword-only `base_url`, `http_client`, and `mailto` (an explicit `mailto` wins over the settings value; lobid asks for a descriptive, stable `User-Agent`). `_default_headers` sends `Accept: application/json`. Resources are cached properties. |
| `dialect.py` | `LOBIDGND_API_BASE_URL`, `LOBIDGND_CONTEXT_URL`, `GND_ENTITY_TYPES` (the eight reconciliation manifest types plus `Person`), and `LOBIDGND_DIALECT` (`size` page size capped at 1000, default 100, offset paging through `from` with `page_start=0`, `max_offset=9999` because upstream answers 500 for deep Elasticsearch windows, `q` query, `sort` verbatim, no cursor, no select, `count_page_size=1` because `size=0` is ignored). |
| `_async/resources.py` | `LobidGndResource[E]`: `_normalize_id` accepts bare ids, `d-nb.info/gnd/` and `lobid.org/gnd/` URLs, and a trailing `.json`; `_build_filter_params` maps `GndFilter(entity_type=...)` to `filter=type:<value>` and passes raw mappings through `serialize_filter_params`. |
| `_async/authorities.py` | `AuthoritiesResource` (`path="search"`): search/iterate/count via the offset dialect; `_item_path` maps the normalized id to `/{id}.json`; `batch_get` ORs the chunk ids into one `q=gndIdentifier:(A OR B)` clause; `exists` is `unsupported_operation` (missing ids answer 500, never 404); `suggest(query, fields=[...])` reads the `format=json:suggest` / `json:<fields>` bare-array answers; `download_jsonl(dest, query=..., filters=..., all_records=False)` streams the full result set of the query through the core `stream()` helper into a temp file that replaces `dest` at the end; without a query it needs `all_records=True`, because `format=jsonl` ignores `size`. |
| `_async/reconcile.py` | `ReconcileResource`: `manifest()` validates `GET /reconcile` into `ReconcileManifest`; `query(queries)` POSTs `queries=<json>` as an `application/x-www-form-urlencoded` body (read-only, retried) and validates the keyed answer into `ReconcileResponse` (`response.candidates("q0")`). `ReconcileQuery` carries `query`, `type`, `limit`, and raw `properties`; raw mappings are accepted as values. |
| `unwrapper.py` | `LobidGndUnwrapper`: `results` reads `member`, `total` reads `totalItems`, `item` returns the body itself, `next_cursor` is always `None` (no cursors), `meta` keeps everything else, including the `aggregation` facets. |
| `config.py` | `LobidGndSettings(BaseApiSettings)`, env prefix `LOBIDGND_`. Defaults: 2 requests per second, concurrency 2 (the usage policy allows 6000 lookups and 30 complex searches per minute). The API needs no credentials. |
| `models/` | Pydantic v2 models, `extra="allow"`, wire-name aliases with `populate_by_name`. `GndResource` covers search members and direct records (search members carry fewer fields; both embed a `@context` key). `IdLabel` coerces plain strings to `{"label": value}` and `SameAsEntry` plain URIs, because field shapes vary between records. `deprecatedUri` is normalized to a list (merged records serve lists). |
| `jsonl.py` | `iter_gnd_jsonl(path)` reads a `download_jsonl()` file line by line into `GndResource` records; broken lines raise `APIError` with the line number. |
| `filters.py` | `GndFilter` with `entity_type`; exists because a bogus filter value upstream answers a silent `totalItems: 0`, so typos should fail on the client. |
| `_sync/*.py` | Generated; never hand-edit. |

## Conventions

- Base URL `https://lobid.org/gnd`; all routes (search, records,
  reconcile, context) live under it.
- No cursors anywhere: paging is `from`/`size`, and `count()` sends
  `size=1`.
- Search answers are JSON-LD list envelopes
  (`@context`, `id`, `totalItems`, `member`, `aggregation`); record
  lookup answers the record body itself; suggest answers a bare array.
- `format=jsonl` ignores `size` and streams the complete result set, so
  bulk downloads need a scoped query.
- Upstream quirks are documented in `docs/lobidgnd/upstream-quirks.md`.
- stdlib logging only; errors raise bibliofabric exceptions.

## Testing

- Offline tests mock HTTP with pytest-httpx; every request needs a
  registered response. They run once in `tests/` (no I/O, model parsing)
  and in both variants under `tests/_async/` and `tests/_sync/` (the root
  `conftest.py` generates `tests/_sync/` before every pytest run; the
  copies are not committed).
- Fixtures are trimmed live payloads under `tests/fixtures/` (search
  member, person and place records, reconcile manifest and answer,
  suggest array, two JSONL country lines).
- Verify against the real API with the example scripts in
  `packages/bibliofabric/examples/lobidgnd/`.
- Gate commands run from the repo root with `uv run`:
  `uv run pytest packages/bibliofabric/tests/lobidgnd tests/test_public_exports.py -q`,
  `uv run ruff check`, `uv run ruff format --check`,
  `uv run python scripts/unasync.py --check`,
  `uv run mkdocs build --strict`.

## Known gaps

- No cursor paging (upstream has none) and no offsets past 9999; use
  `download_jsonl()` for complete result sets.
- `exists()` is unavailable because a missing id answers HTTP 500 with a
  template error body instead of 404, for GET and HEAD alike.
- RDF serializations (`.rdf`, `.ttl`, `.nt`) and the `json:suggest` field
  templates beyond the plain field list are not wrapped.
