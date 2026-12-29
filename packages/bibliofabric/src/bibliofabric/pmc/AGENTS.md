# bibliofabric.pmc: Project Guide

The Pmc client (`bibliofabric.pmc`) is an async + generated-sync Python client for two services of PubMed Central: the ID Converter and the Open Access Subset Open Data bucket.

## Architecture

One generic framework layer (bibliofabric) plus a PMC-specific overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`PmcSyncClient`, `ArticlesSyncResource`, `OpenDataSyncResource`). The resources live in the `_async/resources/` package, which the generator walks like any other folder.

```
PmcClient / PmcSyncClient        # _async/client.py -> _sync/client.py
 ├─ articles                           # _async/resources/articles.py -> _sync/resources/articles.py (cached_property)
 └─ opendata                           # _async/resources/opendata.py -> _sync/resources/opendata.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `PmcClient(BaseApiClient)`. No credentials. The main client points at the ID Converter (`base_url`, `PmcSettings.base_url`); a second internal `BaseApiClient` points at the bucket (`opendata_base_url`) and shares settings, the caller's `http_client`, and the cache. `opendata_base_url` is a read-only property. `aclose()` closes both. |
| `_async/resources/articles.py` | `ArticlesResource(Resource[ArticleIds])` with `path=""` (the base URL is the route, and joining it with an empty path adds the trailing slash). `batch_size = 200`, `_batch_chunk_cap()` 200. `_build_batch_params` sends `ids` (comma-joined) and `idtype`; `_default_params` sends `format=json` plus `tool` and `email`; `_record_keys` keys by the echoed `requested-id`; `_fetch_batch_chunk` drops records that carry `errmsg`. `get()` raises `NotFoundError` for a miss and rejects `select`. `search`, `iterate`, `collect`, `first`, `count` are `unsupported_operation`. `last_warnings` holds `request.warnings` of the last answer. |
| `_async/resources/opendata.py` | `OpenDataResource`: a plain class like ROR's `DumpsResource` because the bucket has no route per id. `versions(pmcid)` lists the `PMC<n>.` prefixes with a delimiter and returns their version numbers. `objects()` and `manifest()` take `version=None` for the highest version, which costs one extra request, and follow continuation pages. `download()` takes a manifest URL, an HTTPS URL of the bucket, a key, or an `ObjectInfo`. It streams through the core `download()` and checks the md5 the source declares; a mismatch removes the file and raises `APIError`. |
| `_sync/**` | Generated sync twins from `_async/**`; never edit by hand. |
| `dialect.py` | Constants: `DEFAULT_IDCONV_BASE_URL`, `LEGACY_IDCONV_BASE_URL`, `IDCONV_MAX_IDS` (200), `IDCONV_ID_TYPES`, `DEFAULT_OPENDATA_BASE_URL`, `OPENDATA_BUCKET`, `S3_XML_NAMESPACE`, `IDCONV_DIALECT` (no paging, sort, query, or select). |
| `ids.py` | Pure helpers: `detect_id_type` (shape of the id; a bare number is a PMID), `normalize_id(value, id_type)`, `pmcid_number` (digits of a PMCID without a version), the `IdType` literal. |
| `s3.py` | Pure helpers: `parse_list_objects(root)` turns a `ListBucketResult` element into a `ListObjectsPage` (prefixes, `ObjectInfo` records, `is_truncated`, `next_continuation_token`); `split_object_source` reads the key and md5 out of an `s3://` URL or a key; `versions_prefix`, `version_prefix`, `metadata_key`. |
| `unwrapper.py` | `IdConvUnwrapper`: `records` of an `ok` envelope; `APIError` when `status` is not `ok` or `records` is not a list of objects (the messages of `errors` go into the error); `NotFoundError` when `item()` finds no record; `total` and `next_cursor` are `None`. |
| `config.py` | `PmcSettings(BaseApiSettings)`, env prefix `PMC_`, `.env` support. Fields `base_url`, `opendata_base_url`, `tool` (`bibliofabric`), `email` (falls back to `mailto`). Defaults: 3 requests per second, concurrency 5. No `api_key`: the route documents none. `contact_params(settings)` and `pmc_settings_of(client)`. |
| `models/` | Pydantic v2 models: `ArticleIds` (+ `ArticleVersion`), `ArticleManifest`, `ObjectInfo`; `extra="allow"`, `populate_by_name=True`, SafeList/SafeStr. `pmid` arrives as a number on both hosts and is held as text (`_NumberAsText`). |

## Conventions

- Two hosts: `https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles` (ID Converter) and `https://pmc-oa-opendata.s3.amazonaws.com` (bucket). No authentication on either.
- The converter takes one id type per request and at most 200 ids; a batch that mixes types raises `ConfigurationError` before any request, and chunks never exceed 200.
- A miss is HTTP 200 with a record that carries `errmsg` and echoes the id as `pmcid`. `batch_get()` leaves the id out; `get()` raises `NotFoundError`.
- Errors raise; an error envelope or a body without a `records` list is `APIError`.
- The S3 XML is parsed with `xml.etree` through the core `decode_xml`; a body that is not a `ListBucketResult` is `APIError`.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/pmc`. To check behavior against the real hosts, run the example scripts in `packages/bibliofabric/examples/pmc/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. Tests use pytest-httpx. The library compares query strings when it matches a registered URL, so `tests/conftest.py` holds the regexes `IDCONV_ROUTE` and `OPENDATA_ROOT` that match a route whatever its parameters; `mocking()` in `test_articles.py` answers each chunk with records for the ids it asks for. Settings are built in `conftest.py` with every field explicit. Real payload fixtures live in `tests/fixtures/` (recorded 2026-12-29, plus two fetchpdf fixtures for PMC1817752).

## Known gaps

- `client.opendata` covers the four per-record routes of the bucket (versions, objects, manifest, download). The daily CSV inventory under `inventory-reports/` and the bucket-wide listings (`metadata/`, the root) are left to a plain S3 client.
- Coverage is the S3 layout in use since August 2026. The legacy FTP files (removed in August 2026), the `oa.fcgi` service, and the old `oa_comm` / `author_manuscript` prefixes stay outside the client.
- The models carry the documented JSON fields. The embargo attributes (`live`, `release-date`), documented for XML only, stay in `extra` under whatever key the JSON uses.
- The client asks the converter for JSON only (`format=json`); the XML, CSV, and HTML representations stay outside the client.
