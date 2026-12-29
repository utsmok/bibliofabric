# bibliofabric.sciencedatabank: Project Guide

The ScienceDataBank client (`bibliofabric.sciencedatabank`) is an async + generated-sync Python client for Science Data Bank (scidb.cn), a Chinese data repository: DOI resolution, file tree listings, and verified single-file downloads.

## Architecture

One generic framework layer (bibliofabric) plus a Science Data Bank overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`ScienceDataBankSyncClient`, `DatasetsSyncResource`).

```
ScienceDataBankClient / ScienceDataBankSyncClient   # _async/client.py -> _sync/client.py
 └─ datasets   # _async/resources/datasets.py -> _sync/resources/datasets.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `ScienceDataBankClient(BaseApiClient)`. No credentials. `base_url` is the listing host (`https://www.scidb.cn`); `download_base_url` is a read-only property (`https://download.scidb.cn/download`). The DataCite read goes through the same HTTP client with an absolute URL, so there is one client for all three hosts. |
| `_async/resources/datasets.py` | `DatasetsResource`: a plain class like ROR's `DumpsResource`, because the repository has no route per record. `resolve(doi)` reads one DataCite record and returns a `DatasetHeader` whose `dataset_id` comes from the landing URL; `NotFoundError` when the URL names no id. `files(dataset_id, version=None)` walks the tree breadth-first from `/<version>`, one folder per POST and paged by `lastIndex` until a page holds fewer than 100 entries; folders repeat a path, and a repeated folder path is listed once. Without a version it lists `V1`, `V2`, and so on and keeps the last version with entries (one first-page request per version). `download(file_or_path, dest, dataset_id=, version=)` streams through the core `download()` and checks the md5 the entry declares; a mismatch removes the file and raises `APIError`. |
| `_sync/**` | Generated sync twins from `_async/**`; never edit by hand. |
| `dialect.py` | Constants: `DEFAULT_BASE_URL`, `LISTING_PATH`, `DEFAULT_DOWNLOAD_BASE_URL`, `DATACITE_DOI_URL`, `SUCCESS_CODE` (20000), `PAGE_SIZE` (100), `DOI_PREFIXES`. |
| `ids.py` | Pure helpers: `is_sciencedatabank_doi`, `parse_dataset_reference` (dataSetId and version out of a landing URL or a bare id; a DOI raises because it carries no id), `listing_version` (`1.0.0` and `v2` become `V1` and `V2`), `next_version` (used by the walk; not exported from the package). |
| `config.py` | `ScienceDataBankSettings(BaseApiSettings)`, env prefix `SCIENCEDATABANK_`, `.env` support. Fields `base_url`, `download_base_url`. Defaults: 5 requests per second, concurrency 4. No credential field: no host needs one. |
| `models/` | Pydantic v2 models: `DatasetHeader` (+ `DatasetTitle`), `FileEntry`, `ListingEnvelope`; `extra="allow"`, `populate_by_name=True`, SafeStr/SafeList. A folder's `md5: ""` is held as `None`. |

There is no `unwrapper.py` and no `filters.py`: the resource is not a `Resource` subclass, and the client passes no unwrapper (the core's `NullUnwrapper` applies).

## Conventions

- Hosts: `https://www.scidb.cn` (listing, POST), `https://download.scidb.cn/download?fileId=` (downloads, GET), `https://api.datacite.org/dois/{doi}` (resolution, GET). No authentication anywhere.
- The listing answers HTTP 200 for everything; the status is the envelope's `code`. 20000 is success; anything else is `APIError` with the code and the body.
- A missing dataset and a wrong version answer code 20000 with `data: []`; `files()` returns an empty list for both and raises `NotFoundError` only when a `version=None` walk finds `V1` empty.
- The listing is a read-only POST, so it is sent with `retry=True`.
- Errors raise; there are no raw-dict fallbacks. Validation failures raise `bibliofabric.ValidationError` with the payload attached.
- No sessions, no loguru: stdlib logging throughout.

## Upstream quirks (measured 2026-12-29)

- The route `.../file/children` answers 404; the working route is `.../file/childrenFileListByPath`.
- `GET /api/sdb-download-service/download?fileId=` answers 404; `downloadFileMole?fileId=` returns the inner tree of an archive as JSON (a preview route). Only `download.scidb.cn/download?fileId=` (and `china.scidb.cn`) serve the bytes.
- The repository's dataset routes (`dataset/details/{id}`, `getFileInfo/{id}`, `dataset/listNew`) answer `PERMISSION NO ACCESS` or `User Not Login` without a login token, so the DOI is resolved through DataCite.
- `10.11922/sciencedb.` DOIs are Handles outside DataCite: `resolve()` raises `NotFoundError` for them.
- `POST /api/sdb-query-service/public/query.advance` is public (code 20000, 10 rows plus facets), but its query key is unknown; there is no search method.
- dataSetIds are hex, `OA_...`, `DM3_...`, or numeric; file names can be Chinese.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/sciencedatabank`. To check behavior against the real hosts, run the example scripts in `packages/bibliofabric/examples/sciencedatabank/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. Tests use pytest-httpx. `listing(pages, httpx_mock)` in `tests/conftest.py` answers every listing POST from a `{path: entries}` map with the page the request's `lastIndex` and `pageSize` ask for (`is_reusable=True`, because a callback matches once by default); an unknown path answers an empty page. Settings are built in `conftest.py` with every field explicit. Real payload fixtures live in `tests/fixtures/`: the two fetchpdf fixtures (`sciencedb_datacite.json`, `sciencedb_listing.json`, recorded 2026-11-13) and five trimmed live payloads recorded 2026-12-29.

## Known gaps

- No search: the public `query.advance` body shape is unread. Unblocked by reading the request body of the website's search page.
- No dataset metadata route: the repository's own routes need a login token. Unblocked by a public route or by parsing the server-rendered header of the landing page (`window.__NUXT__.data[0]` carries `title`, `version`, `doi`, `publisher`, and a JSON-LD block).
- `10.11922` DOIs do not resolve: they are Handles outside DataCite. Unblocked by following the `doi.org` redirect to the landing URL and reading its `dataSetId` (not measured).
- No ZIP download of a whole dataset (`https://china.scidb.cn/getZipFile?dataSetId=&version=`, read from the website's code, not requested).
- A folder entry's shape was measured on one dataset (`98801e186aef47e79f7b7c8b6ad75804`); three other datasets had flat trees.
