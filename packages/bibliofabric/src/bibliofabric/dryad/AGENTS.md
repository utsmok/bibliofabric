# bibliofabric.dryad: Project Guide

The Dryad client (`bibliofabric.dryad`) is an async + generated-sync Python
client for the Dryad API v2 (`https://datadryad.org/api/v2`), the API of the
Dryad data repository. The API answers HAL+JSON.

## Architecture

One generic framework layer (bibliofabric) plus a Dryad-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`DryadSyncClient`,
`DatasetsSyncResource`, ...):

```
DryadClient / DryadSyncClient          # _async/client.py -> _sync/client.py
 |- datasets: DatasetsResource         # _async/datasets.py (cached_property)
 |- versions: VersionsResource         # _async/versions.py (cached_property)
 |- files: FilesResource               # _async/files.py (cached_property)
 `- reports: ReportsResource           # _async/reports.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DryadClient(BaseApiClient)` with `DryadUnwrapper`; pins `Accept: application/json`. With `client_id` and `client_secret` (settings or constructor), mints a bearer token through `ClientCredentialsAuth` at `https://datadryad.org/oauth/token`; with exactly one of the two, raises `ConfigurationError`; otherwise anonymous. `client_secret` is a `SecretStr` settings field. |
| `dialect.py` | `DRYAD_DIALECT` (`per_page` max 100, `page` from 1, `q`, no sort/select/cursor). |
| `_async/resources.py` | `DryadResource[E]` with the `_page_of` helper that validates a HAL envelope into a `Page` with `on_error`/`failures` handling; every scoped list route uses it. |
| `_async/datasets.py` | `DatasetsResource` (`path="datasets"`, `batch_size=0`): `_search_path` returns `search`, so `search`/`iterate`/`collect`/`first`/`count` hit `/search`; `browse()` pages the plain `/datasets` route; `versions()` lists a dataset's versions; `download()` streams the dataset zip. `_normalize_id` runs `normalize_dryad_doi`; `_item_path` percent-encodes the DOI. |
| `_async/versions.py` | `VersionsResource`: `get()` on numeric ids only, `files()` lists one version's files, `download()` streams the version zip. |
| `_async/files.py` | `FilesResource`: `get()`, `by_digest()` (digest percent-encoded in the path), `download()`. |
| `_async/reports.py` | `ReportsResource` (plain class, no model): `names()` parses the `_links.reports` hrefs of `GET /reports`; `download()` streams one report with `Accept: */*`, because the route answers 406 to any other value. |
| `unwrapper.py` | `DryadUnwrapper`: results from the first list under `_embedded`, `total` from `total`, envelope minus `_embedded` as `Page.meta`, no cursors; `item()` raises `APIError` for a body that is not a JSON object. |
| `filters.py` | `DryadSearchFilters` (`/search`: subject, orcid, author, ROR ids, dates, related works) and `DryadBrowseFilters` (`/datasets`: ISSN, journal name, manuscript number, curation status); fields carry camelCase validation and serialization aliases. |
| `ids.py` | `normalize_dryad_doi` returns the lowercased `doi:10.5061/dryad.<suffix>` spelling from bare DOIs, `doi:` spellings, doi.org URLs, and datadryad.org URLs (`/dataset/doi:...`, `/datasets/doi%3A...`, legacy `/dryad.<suffix>`). |
| `models/` | Pydantic v2 models, `extra="allow"`, snake_case fields with camelCase aliases (`_wire` helper). `DryadDataset`, `DryadVersion`, and `DryadFile` read their numeric ids from `_links` through `id`/`version_id` properties. `DryadAuthor.roles` accepts CRediT role objects and plain strings. |
| `_sync/*.py` | Generated; never hand-edit. |

## Conventions

- Metadata reads need no credentials. The download routes (dataset zip,
  version zip, file) require a bearer token; the API answers 401 without
  one, and the client raises `AuthError`.
- The client paces every route at 0.5 requests per second (the documented
  30 per minute of anonymous callers); concurrency defaults to 2.
- The Dryad DOI prefix is `10.5061`; `normalize_dryad_doi` rejects anything
  else with `ConfigurationError`. Version and file ids must be digits.
- `search()` always maps to the `/search` route; the plain `/datasets`
  route is `browse()`. There is no sort, cursor, or select anywhere.

- Base URL `https://datadryad.org/api/v2` for every read; the
  client-credentials token is minted at the fixed
  `https://datadryad.org/oauth/token`.

## Testing patterns

- Tests live in `tests/dryad/_async/` with pytest-httpx; the root
  `conftest.py` generates the `_sync` twins. `tests/dryad/conftest.py`
  builds `DryadSettings(_env_file=None, client_id=None, client_secret=None)`
  plus fast throttle and retry settings, and holds fixture builders.
- Fixtures in `tests/dryad/fixtures/` are trimmed live payloads
  (browse page, search page, dataset detail, versions page, version,
  files page, file, digest page, reports envelope, 404 and 401 bodies).
- Encoded paths are asserted through `request.url.raw_path` (`url.path`
  decodes `%3A` back to `:`).
- The client-credentials flow is tested with a mocked `POST
  https://datadryad.org/oauth/token`; no live credentials exist.

## Upstream quirks

See `docs/dryad/upstream-quirks.md` for the live-verified list: page 0
aliases page 1, `per_page` silently clamps at 100, ids live in `_links`,
download routes need tokens (large version zips answer 405 first), the
report index can answer an empty list, `/reports/{name}` serves the
CSVs today but has answered 404, and the report route once answered 406
to any `Accept` but `*/*`.
