# bibliofabric.icite: Project Guide

The iCite client (`bibliofabric.icite`) is an async + generated-sync Python
client for the NIH iCite API (`https://icite.od.nih.gov/api`), which serves
PubMed biomedicine records with citation metrics (Relative Citation Ratio,
APT, NIH percentile, citing and cited PMIDs).

## Architecture

One generic framework layer (bibliofabric) plus an iCite-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`ICiteSyncClient`,
`PubsSyncResource`):

```
ICiteClient / ICiteSyncClient     # _async/client.py -> _sync/client.py
 └─ pubs                          # _async/pubs.py -> _sync/pubs.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `ICiteClient(BaseApiClient)`. No credentials. Keyword-only `mailto=` puts a contact address in the `User-Agent`. `_default_headers` sends `Accept: application/json` (the API also speaks CSV). Exposes `pubs` as a cached property. |
| `dialect.py` | Constants. `ICITE_API_BASE_URL`, `ICITE_PUBS_PATH`, `ICITE_MAX_PMIDS_PER_REQUEST` (300, a gateway request-line guard, not an API rule), and `ICITE_DIALECT` (no paging, no sort, no select, no query parameter; `max_page_size` 300 caps batch chunks). |
| `_async/resources.py` | `ICiteResource[E]`: `_normalize_id` accepts bare PMIDs and `pubmed.ncbi.nlm.nih.gov` URLs and rejects anything else (iCite silently answers its first 1000 records for values it cannot parse); `_build_batch_params` joins one chunk into the `pmids` parameter and refuses other fields; `exists()` reads `GET` because the route answers 200 for unknown PMIDs. |
| `_async/pubs.py` | `PubsResource`: `get()` hits `/pubs/{pmid}`; `batch_get_by_pmid()` wraps the framework `batch_get(field="pmid")` and rejects a single string; `search`, `iterate`, `collect`, `first`, and `count` are `unsupported_operation` stubs, because the API has no list route. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `unwrapper.py` | `ICiteUnwrapper`: reads `{"data": [...]}`; `results()` raises `APIError` when `data` is not a list; `item()` raises `NotFoundError` on `{"data": []}` (the unknown-PMID answer); totals, cursors, and metadata are always empty. |
| `config.py` | `ICiteSettings(BaseApiSettings)`, env prefix `ICITE_`, `.env` support. Defaults: 2 requests per second, concurrency 3. iCite documents no rate limit and sends no rate-limit headers. |
| `export.py` | Registers the `as_record` adapter for `Publication`: title, authors (family and given when split; collective authors have `fullName` only), year, journal abbreviation, lower-case DOI, PMID, reference PMIDs, citation count, and RCR/APT/NIH percentile in `extra`. Imported for its side effect from `__init__.py`. |
| `models/` | Pydantic v2 models (`Publication`, `Author`), `extra="allow"`, every field optional: iCite omits `authors` for records without a parsed author list and answers `null` for metrics without input. |

## Conventions

- Base URL `https://icite.od.nih.gov/api`. No authentication. Biomedicine
  (PubMed) coverage only.
- No search, no paging, no sort, no field selection. The list operations
  raise `ConfigurationError` without a request.
- Batches chunk at 300 ids per request; the gateway answers 413 on request
  lines above about 4 KB (observed near 450 eight-digit PMIDs).
- Unknown PMIDs vanish: batches drop them without a marker, and the
  single-record route answers `{"data": []}` with 200.
- A body without a `data` list raises `APIError`.
- Only bare PubMed ids are sent; anything else raises `ConfigurationError`.
- No sessions, no loguru: stdlib logging throughout.
