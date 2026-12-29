# bibliofabric.mendeleydata: Project Guide

The Mendeley Data client (`bibliofabric.mendeleydata`) is an async + generated-sync Python
client for the public API of Mendeley Data (`https://data.mendeley.com/public-api`), the
research data repository of Elsevier, and for its OAI-PMH repository
(`https://data.mendeley.com/oai`). The API answers plain JSON without an envelope.

## Architecture

One generic framework layer (bibliofabric) plus a Mendeley Data overlay. Async I/O modules
under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/`
twins (`MendeleyDataSyncClient`, `DatasetsSyncResource`, `MetricsSyncResource`,
`CustomersSyncResource`, and `MendeleyDataSyncResource` for the shared base):

```
MendeleyDataClient / MendeleyDataSyncClient     # _async/client.py -> _sync/client.py
 |- datasets: DatasetsResource                   # _async/resources/datasets.py (cached_property)
 |- metrics: MetricsResource                     # _async/resources/metrics.py (cached_property)
 |- customers: CustomersResource                 # _async/resources/customers.py (cached_property)
 `- oai: OaiPmhResource                          # the shared harvester of the core
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `MendeleyDataClient(BaseApiClient)` with `MendeleyDataUnwrapper` and `NoAuth`. No credentials. Keyword-only `mailto=` puts a contact address in the `User-Agent` (explicit argument wins over `MendeleyDataSettings.mailto`). `_default_headers` sends `Accept: application/json`. `_on_response` reads every JSON answer with HTTP 200 and raises the error that an error body names (`unwrapper.envelope_error`); non-JSON bodies, `HEAD` answers, and streams that are not consumed stay alone. `oai` mounts `OaiPmhResource` at `<host of base_url>/oai` with `error_status=None`. |
| `dialect.py` | `MENDELEY_DATA_API_BASE_URL`, `MENDELEY_DATA_OAI_BASE_URL`, `ROOT_FOLDER_ID` (`"root"`), `FILE_EVENTS`, and `MENDELEY_DATA_DIALECT` (no page size, page, sort, query, or select: there is no list or search route). |
| `_async/resources/base.py` | `MendeleyDataResource[E]`: `exists()` through `GET` because `HEAD` answers 200 for an unknown id; `_list_of()` validates a bare JSON array; `_check_version()` and `_check_no_select()` guard arguments before a request. |
| `_async/resources/datasets.py` | `DatasetsResource` (`path="datasets"`, `batch_size=1`): `get(id, version=)`, `get_by_doi(doi)`, `versions(id)`, `snapshot(id, version=)`, `files(id, folder_id=, version=)`, `iter_files(id, version=)` (root, then every folder), `folders(id, version)`, `file(id, file_id, version=)`, `file_url(id, file_id, version=, viewed=)`, `download_file(id, file_id, dest)`. `_fetch_batch_chunk` sends one `GET` per id; a missing id is absent from the result. `search`, `iterate`, `collect`, `first`, `count` raise `ConfigurationError`. |
| `_async/resources/metrics.py` | `MetricsResource` (`path="dataset_metrics/datasets"`): `get(dataset_id)` and `exists()` from the base. |
| `_async/resources/customers.py` | `CustomersResource` (`path="customers"`): `get(customer_id)` from the base. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `ids.py` | `MendeleyDataDoi(dataset_id, version)` with `doi` and `versioned_doi`; `normalize_mendeley_data_doi(value)` reads both DOI forms, the `doi:` spelling, doi.org URLs, and dataset page URLs (with or without a version); `normalize_dataset_id(value)` reads the bare id and a dataset page URL without a version. Anything else raises `ConfigurationError`. |
| `unwrapper.py` | `MendeleyDataUnwrapper`: `results()` requires a JSON array, `item()` a JSON object, no total, cursor, or meta. `envelope_error(body)` maps an error body to `NotFoundError` (404), `WithheldError` (451), `RateLimitError` (429), `AuthError` (401, 403), `ConfigurationError` (400), `APIError` (other). |
| `config.py` | `MendeleyDataSettings(BaseApiSettings)`, env prefix `MENDELEYDATA_`, `.env` support. Defaults: 2 requests per second, concurrency 5, `timeout` 30 seconds from the core. |
| `models/` | Pydantic v2 models with the `MendeleyData` prefix, `extra="allow"`, SafeList/SafeStr from bibliofabric. `models/dataset.py` (the dataset record and its parts), `models/file.py` (file, content details, folder, version), `models/snapshot.py` (the registered metadata record), `models/metrics.py` (dataset metrics, customer). Timestamps become `datetime`; `MendeleyDataVersion.publish_date` is `date` or `datetime`; `download_expiry_time` stays a string. |

## Conventions

- Base URL `https://data.mendeley.com/public-api`. No authentication. The documented gateway `https://api.data.mendeley.com` answers 401 without a bearer token and is out of scope.
- The public API has no list or search route; the OAI-PMH repository is the list route (`client.oai.iterate_records()`).
- Every error arrives as an HTTP 200 body: `{"error": 404}`, `{"error": 400}`, or `{"error": {"message": ..., "status": 404}}`. The client raises before any caller sees the body.
- The routes take the bare lowercase dataset id; DOIs are split by `normalize_mendeley_data_doi` (both forms).
- `folder_id` and `version` are both required on the files route; the route ignores `$limit` and answers the whole folder.
- The record of the latest version carries its files; the record of an older version has no `files` key and `"size": 0`.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/mendeleydata`. To check behavior against the real API, run the example script in `packages/bibliofabric/examples/mendeleydata/`.

## Testing patterns

- Tests live in `tests/mendeleydata/_async/` with pytest-httpx; the root `conftest.py` generates the `_sync` twins. `tests/mendeleydata/conftest.py` builds `MendeleyDataSettings(_env_file=None, mailto=None, user_agent=None)` plus fast throttle and retry settings, and holds the fixture loader. `tests/mendeleydata/test_ids.py` is pure and runs once.
- Fixtures in `tests/mendeleydata/fixtures/` are trimmed live payloads captured 2026-12-28 and 2026-12-29: dataset records (latest, older version without a `files` key, embargo dates, funders, no owner), versions, files of the files route, one file, folders, snapshots, metrics, customer, the file URL answer, the three error bodies, and OAI-PMH documents (Identify, two ListRecords pages, an error).
- Error bodies are registered like any JSON answer (`add_response(json={"error": 404})`) and the test asserts the raised class and `error.response.status_code == 200`.
- OAI-PMH responses are matched with `httpx.URL(OAI_URL, params=...)` so the resumption token compares decoded.

## Known gaps

- No list or search route in the public API; the documented `/datasets` and `/search` routes need a bearer token.
- The single-file route serves the files of the latest version only.
- A version under a current embargo or moratorium was not observed; the docs say so.
- The snapshot's `custom_metadata` stays an untyped mapping because no sampled dataset carried a value.
