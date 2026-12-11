# bibliofabric.nasads: Project Guide

The NASA ADS client (`bibliofabric.nasads`) is an async + generated-sync
Python client for the NASA ADS Developer API
(https://api.adsabs.harvard.edu/v1).

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`NasAdsSyncClient`,
`RecordsSyncResource`, `TokensSyncResource`, `ExportsSyncResource`,
`MetricsSyncResource`, `LibrariesSyncResource`, `VaultSyncResource`):

```
NasAdsClient / NasAdsSyncClient
 ├─ records    # _async/records.py -> _sync/records.py
 ├─ tokens     # _async/tokens.py  -> _sync/tokens.py
 ├─ exports    # _async/exports.py -> _sync/exports.py
 ├─ metrics    # _async/metrics.py -> _sync/metrics.py
 ├─ libraries  # _async/libraries.py -> _sync/libraries.py
 └─ vault      # _async/vault.py   -> _sync/vault.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `NasAdsClient(BaseApiClient)` with `NasAdsUnwrapper`, `StaticTokenAuth`, `Accept: application/json`, cached resource properties. Refuses to start without a token. Routes `search/query` to the `"search"` class and `search/bigquery` to `"bigquery"` (`_rate_class`), watches the `X-RateLimit-Limit`/`-Remaining`/`-Reset` headers (epoch reset) through the core quota hook. |
| `config.py` | `NasAdsSettings`, env prefix `NASADS_`, `api_token` as `SecretStr`, defaults 1 request per second and concurrency 1, and per-endpoint daily caps in `window_limits` (`"search"` 5,000 per 24-hour window, `"bigquery"` 100). |
| `dialect.py` | `NASADS_DIALECT`: `rows` (default 10, max 2,000), `start` offset paging, Solr `cursorMark` cursor paging (`*` start), `sort`, `q`, `fl`. |
| `unwrapper.py` | `NasAdsUnwrapper`: `response.docs` out of the Solr envelope, `response.numFound`, `response.nextCursorMark`; `meta` flattens the envelope minus `docs` (keeps `responseHeader` and `highlighting`). |
| `_async/resources.py` | `NasAdsResource` base: sort normalized to the `field direction` grammar (`_format_sort`), filters serialized as repeatable `fq` entries (`_build_filter_params`). |
| `_async/records.py` | `RecordsResource`: `search`/`iterate`/`count` on `search/query`, `get()` as a `q=bibcode:` search, `bigquery()` posting the `big-query/csv` payload. `batch_get` and `exists` are unsupported. |
| `_async/tokens.py` | `TokensResource`: `parse()` on `search/tokens`; every inherited operation is unsupported. |
| `_async/exports.py` | `ExportsResource`: `export()` (18 formats), `csl()`, `custom()` on POST, `single()` on the GET route. |
| `_async/metrics.py` | `MetricsResource`: `compute()` on `POST /metrics` (bibcode list, `types`, `histograms`) and `get()` on `GET /metrics/{bibcode}`. |
| `_async/libraries.py` | `LibrariesResource`: `list()` on `GET /biblib/libraries`, `get()` on `GET /biblib/libraries/{library_id}` with `start`/`rows` document paging, `sort`, `fl` (`select=`), `raw`, `notes`. Read-only; a public library is served by the same route. |
| `_async/vault.py` | `VaultResource`: `get()` on `GET /vault/query/{queryId}`, `execute()` on `GET /vault/execute_query/{queryId}` (`jsonobj` header override, Solr envelope into a `Page[Doc]`). Read-only. |
| `filters.py` | `RecordFilters` with the documented filter fields; extra fields allowed. |
| `models.py` | `Doc` (fl-dependent record, `extra="allow"`), `Token`, `TokenAnalysis`, `ExportResult`; the metrics models (`MetricsResponse` with `MetricsStats`, `MetricsCitationStats`, `MetricsIndicators`, `MetricsHistograms`; space-containing keys are pydantic aliases), the libraries models (`Library`, `LibraryList`, `LibraryContents`, `LibraryUpdates`), and `StoredQuery`. |

## Conventions

- Base URL `https://api.adsabs.harvard.edu/v1`. Token auth on every route.
- Every route needs a token (`Authorization: Bearer`, `StaticTokenAuth`).
  The constructor raises `ConfigurationError` when none is set; get one at
  https://ui.adsabs.harvard.edu/user/settings/token and set
  `NASADS_API_TOKEN`, `api_token=`, or `token=`.
- Rate classes are per endpoint: `_rate_class` sends `search/query` as
  `"search"` and `search/bigquery` as `"bigquery"`; every other route stays
  in `"default"`. The core limiter caps `"search"` at 5,000 requests and
  `"bigquery"` at about 100 per fixed 24-hour window (`window_limits`), and
  the quota header hook (`quota_headers` on the client, epoch
  `X-RateLimit-Reset`) holds a class until ADS reports the reset (midnight
  UTC). `quota_exceeded` decides wait (default) or raise
  (`QuotaExhaustedError`); `max_quota_wait` bounds the wait.
- The search API is Solr. `sort` takes `"date:desc"`, `"date desc"`, or a
  bare `"date"` (sent as `date asc`); a sequence joins with `", "`. Each
  filter criterion becomes one `fq` entry; a list becomes
  `field:(a OR b)`, and a bare `A TO B` range goes on the wire as
  `[A TO B]`.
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
- The metrics, libraries, and vault routes have no own documented daily
  quota, so `_rate_class` leaves them in the `"default"` class (paced at
  one request per second); the quota header hook still honors whatever
  limits ADS advertises for them in `X-RateLimit-*`.
- The metrics answers name their keys with spaces (`basic stats`,
  `number of papers`); the models map them through pydantic aliases, and a
  section is `None` unless the request's `types` list asked for it.
  `metrics.get()` answers without indicators and time series and takes no
  field selection.
- The libraries resource is read-only (`list()`, `get()`); creating,
  editing, and deleting libraries and documents stay unwrapped. A public
  library is read through the same `get()` route; the published
  `biblib-service` registers no separate public route.
- `vault.get()` and `vault.execute()` are read-only; saving a query is the
  `POST /vault/query` write route and stays unwrapped. `execute()` returns
  a `Page[Doc]` from the Solr envelope; the paging parameters live in the
  stored query, and `override=` replaces parts of it through the
  documented `jsonobj` header.

## Upstream sources

Built from the published documentation, no live calls:

- Notebooks `API_documentation_Python/Metrics_API_Python.ipynb`,
  `API_documentation_Python/Libraries_API_Python.ipynb`, and
  `API_documentation_UNIXshell/Converting_curl_to_python.ipynb` in
  https://github.com/adsabs/adsabs-dev-api.
- OpenAPI services `openapi/services/metrics.yaml`, `biblib.yaml`, and
  `vault.yaml` in the same repository (the public subset they render at
  https://ui.adsabs.harvard.edu/help/api/api-docs.html comes from
  `openapi_public.yaml`).
- The `adsabs/biblib-service` source, for the public-library read route and
  the route list.
- The repository `README.md` rate-limit section: limits are per endpoint,
  advertised in `X-RateLimit-*`, reset at midnight UTC; no numeric daily
  quota is published for the metrics, biblib, or vault routes.

## Upstream quirks

See `docs/nasads/upstream-quirks.md`.

## Testing

`tests/nasads/_async/` is the source of truth; the root `conftest.py`
generates the `tests/_sync/` twins before every pytest run, and they are
not committed. pytest-httpx carries the responses. Fixtures in
`tests/fixtures/` are documentation samples: trimmed from the recorded
responses published in the `adsabs-dev-api` notebooks and OpenAPI service
descriptions (`metrics.yaml`, `biblib.yaml`, `vault.yaml`), with
illustrative values where the documentation names keys but not numbers; no
fixture came from a live call, because this client was built without
credentials. `parse()`, the export GET answer shape, and every new
metrics, libraries, and vault answer in particular need a live check with
a real token.

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate twins with
`uv run python scripts/unasync.py` and run the offline suite with
`uv run pytest packages/bibliofabric/tests/nasads`. The example scripts in
`packages/bibliofabric/examples/nasads/` are the live checks; they read the
token from a `.env` file (`metrics.py` and `libraries.py` included).
