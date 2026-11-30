# bibliofabric.inspirehep: Project Guide

The InspireHep client (`bibliofabric.inspirehep`) is an async +
generated-sync Python client for the INSPIRE-HEP REST API.

## Architecture

One generic framework layer (bibliofabric) plus an INSPIRE-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`InspireHepSyncClient`,
`LiteratureSyncResource`, ...):

```
InspireHepClient / InspireHepSyncClient   # _async/client.py -> _sync/client.py
 ├─ literature, authors                   # extra routes (identifier lookup, formats, citations)
 └─ institutions, journals, jobs, seminars,
    conferences, experiments, data        # _async/collections.py, plain collections
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `InspireHepClient(BaseApiClient)`. No credentials. Keyword-only `mailto=` puts a contact address in the `User-Agent`. `default_headers` sends `Accept: application/json`. Exposes nine collections as cached properties. |
| `dialect.py` | Constants and `INSPIREHEP_DIALECT`: `q`, `sort`, `size` (cap 1000, default 25, iterate 100), `page` from 1, `max_offset` 9999 (the API rejects search windows past record 10000), `fields` as the select parameter, plus the documented sort orders per collection (`SORT_ORDERS`) and the literature formats (`LITERATURE_FORMATS`). |
| `_async/resources.py` | `InspireHepResource[E]`: the shared dialect and `_normalize_id` (accepts recid, int, and record URLs); `_build_batch_params` ORs a chunk into `q=control_number:a OR control_number:b`, which every collection answers. |
| `_async/literature.py` | `LiteratureResource`: `by_doi` and `by_arxiv` (identifier routes), `formatted` (BibTeX, LaTeX EU/US, CV, JSON, JSON-expanded as text), `citations` (one page of citing records from the `metadata` envelope), `iterate_citations` (page walk). |
| `_async/authors.py` | `AuthorsResource.by_orcid` (identifier route). |
| `_async/collections.py` | Seven plain collection classes, one per collection, each only naming `path` and `model`. |
| `_sync/*.py` | Generated sync twins; never edit by hand. |
| `unwrapper.py` | `InspireHepUnwrapper`: reads `hits.hits` and `hits.total`, unwraps single records, keeps `links` (with `next` and format URLs) in `Page.meta`, `next_cursor` always `None` (page paging only). |
| `config.py` | `InspireHepSettings(BaseApiSettings)`, env prefix `INSPIREHEP_`. Defaults: 2 requests per second, concurrency 2, inside the documented 15 requests per 5 seconds per IP; `uniform_pace_clears_rate_limits = True`. |
| `models/` | Pydantic v2 models per collection (`extra="allow"`, all fields optional, `SafeList`/`SafeStr`). `common.py` holds the envelope (`InspireHepRecord` with `id`, `created`, `updated`, and a `control_number` property into `metadata`) and shared blocks (titles, abstracts, DOIs, ids, `$ref` links). |

## Conventions

- Base URL `https://inspirehep.net/api`. No authentication. Search params:
  `q`, `sort`, `size`, `page`, `fields`; facet filters (for example
  `start_date=upcoming` on seminars) go through plain `filters` mappings.
- Record ids are numeric recids; `get` accepts int, string, and record URLs.
  `batch_get(ids, field="id")` ORs the recids into one `q`.
- The API ignores unknown parameters, including an unknown `sort`, so the
  client sends sort values as given and documents the valid ones instead of
  guarding them.
- Rate limits: 15 requests per 5 seconds per IP; blocked requests also count
  against the window, so the default pace is 2 requests per second. 429s
  retry through the core `Retry-After` wait.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/inspirehep`. To check behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/inspirehep/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the
`tests/_sync/` copies before every pytest run, and they are not committed.
`tests/test_sync_in_event_loop.py` is hand-written. Tests use pytest-httpx:
responses are registered with `add_response(json=...)`, and the outgoing
shape is asserted through `httpx_mock.get_requests()`. Fixtures in
`tests/fixtures/` are trimmed live payloads (literature recid 451647 and
one record per other collection). Deep paging past the 10000-record window
and unknown literature formats raise `ConfigurationError` before any request.

## Known gaps

- The models type the documented `metadata` fields; the full INSPIRE schemas
  are larger, and untyped fields ride along through `extra="allow"`.
- Author email addresses are hidden without authentication and harvesting
  them is not allowed, so no model or method touches them.
- `POST /api/bibliography-generator` is not wrapped (write-shaped route).
- Alternative formats are wrapped for single literature records
  (`formatted`); format parameters on search routes stay reachable through
  raw `params=` and the `links` in `Page.meta`.
