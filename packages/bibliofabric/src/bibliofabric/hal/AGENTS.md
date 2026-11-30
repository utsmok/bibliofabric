# bibliofabric.hal: Project Guide

bibliofabric.hal is an async + generated-sync Python client for the HAL search
and referential API (the Solr service of the French open archive, CCSD).

## Architecture

One generic framework layer (bibliofabric) plus a HAL-specific overlay. Async
I/O modules under `_async/` are the single source of truth; `scripts/unasync.py`
generates the `_sync/` twins:

```
HalClient / HalSyncClient
 ├─ documents          # /search/ + document lookups
 ├─ in_portal(code)    # /search/{code} for one portal (lowercase)
 ├─ in_collection(code)# /search/{code} for one collection (uppercase)
 ├─ structures         # /ref/structure
 ├─ journals           # /ref/journal
 ├─ authors            # /ref/author
 ├─ domains            # /ref/domain
 ├─ instances          # /ref/instance (offset paging only)
 ├─ anr_projects       # /ref/anrproject
 ├─ european_projects  # /ref/europeanproject
 ├─ metadata           # /ref/metadatalist
 └─ document_types     # /ref/doctype (non-Solr envelope)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `HalClient(BaseApiClient)`. No credentials; keyword-only `base_url`, `http_client`, and `mailto`. `_default_headers` sends `Accept: application/json`. Resources are cached properties; `in_portal` and `in_collection` return fresh `DocumentsResource` instances bound to `search/{code}`. |
| `_async/resources.py` | `HAL_API_BASE_URL`, `HAL_DIALECT` (`rows`, `start`, `cursorMark` with `*` start, `sort`, `fl`, `q`, `count_page_size=0`, `iterate_page_size=500`, `max_page_size=10000`) and `HAL_INSTANCE_DIALECT` (no cursor, because the `ref/instance` index has no `docid`). `HalResource` sends `wt=json` plus a per-resource `fl` (`default_fields`), turns filters into one ANDed `fq` parameter, and injects `docid asc` as the cursor sort when the caller passes none. |
| `_async/documents.py` | `DocumentsResource`. `document_query()` normalizes a docid, HAL identifier (`hal-03923934`), DOI, or record URL (last path segment, `v<n>` suffix dropped) into a Solr query; `get()` runs it as a one-row search and raises `NotFoundError` on zero results, because the API has no single-record route. `by_doi()` returns a list (records can share a DOI). `batch_get` ORs a chunk into one `field:(a OR b)` query, `batch_size` 100. |
| `_async/references.py` | `RefResource` implements `get()`/`exists()` by quoted `docid` query. Concrete resources: structures, journals, authors, domains, instances (get by `id`, offset dialect), projects (ANR path by default; the European path is a constructor `path=` override), metadata. |
| `_async/doctypes.py` | `DocumentTypesResource.list_types()` reads `/ref/doctype`, which answers a non-Solr envelope (`response.result.doc` of `{"str": [code, label], "arr": {"doc": [...]}}`) in one unpaged request; `parse_doctypes()` turns it into `Doctype` records with children. |
| `unwrapper.py` | `HalUnwrapper` (plain module, no sync twin): reads `response.docs`, `response.numFound`, and the top-level `nextCursorMark` (a repeated cursor means exhaustion, which the framework stops on); puts every other top-level key, `facet_counts` included, into `Page.meta`; raises `APIError` on the 200 `{"error": ...}` body. |
| `config.py` | `HalSettings(BaseApiSettings)`, env prefix `HAL_`. Defaults: 3 requests per second, concurrency 2 (the documentation asks for fewer than 5 to 10 requests per second). No credentials. |
| `filters.py` | `DocumentFilters` (`extra="allow"`): every criterion becomes an `alias:value` clause, sequences OR inside parentheses, `has_doi` expands to `doiId_s:["" TO *]` (or its negation). There is no `has_file`: `fileMain_s:*` answers 0 when combined with another clause. |
| `models/` | Pydantic v2 models, `extra="allow"`, Solr field aliases, `SafeStr`/`SafeList`/`SafeInt` coercion. `HalDocument` covers the stable core schema; unknown `fl` fields survive in `model_extra`. `HalStructure` types the `parent*` fields as lists because Solr serves them multivalued. |

## Conventions

- Base URL `https://api.archives-ouvertes.fr`. No authentication.
- Upstream errors arrive as HTTP 200 with `{"error": ...}`; unknown paths
  answer the HTML documentation page with 200.
- `rows` is silently capped at 10000; invalid values and unknown fields are
  silently ignored. `/ref/instance` ignores `rows` and `start`.
- Cursor paging requires a unique-key sort; `nextCursorMark` repeats unchanged
  when exhausted.
- The full quirk list lives in `docs/hal/upstream-quirks.md`.
- stdlib logging only; errors raise bibliofabric exceptions.

## Testing

- Offline tests mock HTTP with pytest-httpx; every request needs a registered
  response. They run once in `tests/hal/` (`test_models.py`,
  `test_sync_in_event_loop.py`) and in both variants under
  `tests/hal/_async/` and `tests/hal/_sync/` (the root `conftest.py` generates
  `tests/hal/_sync/` before every pytest run; the copies are not committed).
- Fixtures under `tests/hal/fixtures/` are trimmed live payloads.
- Verify against the real API with the example scripts in
  `packages/bibliofabric/examples/hal/`.
- Gate commands run from the repo root with `uv run`:
  `uv run pytest packages/bibliofabric/tests/hal tests/test_public_exports.py`,
  `uv run ruff check`, `uv run ruff format --check`,
  `uv run ty check packages/bibliofabric/src packages/bibliofabric/tests packages/bibliofabric/examples tests scripts/unasync.py conftest.py`,
  `uv run python scripts/unasync.py --check`,
  `uv run mkdocs build --strict`.

## Known gaps

- `/ref/metadata` answers HTTP 500 upstream; the metadata value table is at
  `/ref/metadatalist`.
- `/search/authorstructure` (author-to-structure affiliations) is not wrapped;
  its `firstName_t`/`lastName_t` parameters did not answer a usable Solr
  envelope during the live probe.
- No file-presence filter: the upstream `fileMain_s` presence queries return 0
  when combined with another clause.
