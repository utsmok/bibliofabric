# bibliofabric.nasads: Project Guide

The NASA ADS client (`bibliofabric.nasads`) is an async + generated-sync
Python client for the NASA ADS Developer API
(https://api.adsabs.harvard.edu/v1).

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`NasAdsSyncClient`,
`RecordsSyncResource`, `TokensSyncResource`, `ExportsSyncResource`):

```
NasAdsClient / NasAdsSyncClient
 ├─ records    # _async/records.py -> _sync/records.py
 ├─ tokens     # _async/tokens.py  -> _sync/tokens.py
 └─ exports    # _async/exports.py -> _sync/exports.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `NasAdsClient(BaseApiClient)` with `NasAdsUnwrapper`, `StaticTokenAuth`, `Accept: application/json`, cached resource properties. Refuses to start without a token. |
| `config.py` | `NasAdsSettings`, env prefix `NASADS_`, `api_token` as `SecretStr`, defaults 1 request per second and concurrency 1. |
| `dialect.py` | `NASADS_DIALECT`: `rows` (default 10, max 2,000), `start` offset paging, Solr `cursorMark` cursor paging (`*` start), `sort`, `q`, `fl`. |
| `unwrapper.py` | `NasAdsUnwrapper`: `response.docs` out of the Solr envelope, `response.numFound`, `response.nextCursorMark`; `meta` flattens the envelope minus `docs` (keeps `responseHeader` and `highlighting`). |
| `_async/resources.py` | `NasAdsResource` base: sort normalized to the `field direction` grammar (`_format_sort`), filters serialized as repeatable `fq` entries (`_build_filter_params`). |
| `_async/records.py` | `RecordsResource`: `search`/`iterate`/`count` on `search/query`, `get()` as a `q=bibcode:` search, `bigquery()` posting the `big-query/csv` payload. `batch_get` and `exists` are unsupported. |
| `_async/tokens.py` | `TokensResource`: `parse()` on `search/tokens`; every inherited operation is unsupported. |
| `_async/exports.py` | `ExportsResource`: `export()` (18 formats), `csl()`, `custom()` on POST, `single()` on the GET route. |
| `filters.py` | `RecordFilters` with the documented filter fields; extra fields allowed. |
| `models.py` | `Doc` (fl-dependent record, `extra="allow"`), `Token`, `TokenAnalysis`, `ExportResult`. |

## Conventions

- Every route needs a token (`Authorization: Bearer`, `StaticTokenAuth`).
  The constructor raises `ConfigurationError` when none is set; get one at
  https://ui.adsabs.harvard.edu/user/settings/token and set
  `NASADS_API_TOKEN`, `api_token=`, or `token=`.
- The search API is Solr. `sort` takes `"date:desc"`, `"date desc"`, or a
  bare `"date"` (sent as `date asc`); a sequence joins with `", "`. Each
  filter criterion becomes one `fq` entry; a list becomes
  `field:(a OR b)`.
- `iterate()` pages by `cursorMark` and stops when the answer repeats the
  sent cursor. Cursor paging needs a stable `sort`, which the caller must
  pass.
- `records.get(bibcode)` is a search, not a route: without hits it raises
  `NotFoundError`. Its default `select` asks for the common bibliographic
  fields, because the API default `fl=id` returns only the internal id.
- `bigquery()` caps its list at 2,000 bibcodes and asks for as many rows as
  bibcodes, since the API default `rows=10` ignores the list size. ADS
  allows about 100 bigquery requests per day.
- `exports.single()` returns the export string itself; the POST routes
  return `{"msg", "export"}`.

## Upstream quirks

See `docs/nasads/upstream-quirks.md`.

## Testing

`tests/nasads/_async/` is the source of truth; the root `conftest.py`
generates the `tests/_sync/` twins before every pytest run, and they are
not committed. pytest-httpx carries the responses. Fixtures in
`tests/fixtures/` are trimmed from the recorded responses published in the
`adsabs-dev-api` notebooks and OpenAPI examples; no fixture came from a
live call, because this client was built without credentials. `parse()`
and the export GET answer shape in particular are documented only by the
route list and need a live check with a real token.

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate twins with
`uv run python scripts/unasync.py` and run the offline suite with
`uv run pytest packages/bibliofabric/tests/nasads`. The example scripts in
`packages/bibliofabric/examples/nasads/` are the live checks; they read the
token from a `.env` file.
