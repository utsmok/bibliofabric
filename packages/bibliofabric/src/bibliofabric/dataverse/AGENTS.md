# bibliofabric.dataverse: Project Guide

The Dataverse client (`bibliofabric.dataverse`) is an async + generated-sync Python client for the Dataverse native API and search API. One client serves every Dataverse installation; the default base URL points at the Harvard Dataverse.

## Architecture

One generic framework layer (bibliofabric) plus a Dataverse-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`DataverseSyncClient`, `DatasetsSyncResource`, ...):

```
DataverseClient / DataverseSyncClient   # _async/client.py -> _sync/client.py
 |- search: SearchResource             # _async/search.py (cached_property)
 |- dataverses: DataversesResource     # _async/dataverses.py (cached_property)
 |- datasets: DatasetsResource         # _async/datasets.py (cached_property)
 |- files: FilesResource               # _async/files.py (cached_property)
 |- access: AccessResource             # _async/access.py (cached_property)
 |- info: InfoResource                 # _async/info.py (cached_property)
 `- metrics: MetricsResource           # _async/metrics.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DataverseClient(BaseApiClient)` on `https://dataverse.harvard.edu/api/v1/` with `DataverseUnwrapper`. Keyword-only `api_key=` and `base_url=` override the settings values (an explicit `api_key=""` forces anonymous access). |
| `config.py` | `DataverseSettings(BaseApiSettings)`, env prefix `DATAVERSE_`: `base_url`, `api_key`, defaults 1 req/s, concurrency 5. No special rate class: no limit is documented and reads at 2 req/s answered no 429s. |
| `dialect.py` | `DATAVERSE_DIALECT` (`per_page` max 1000, offset param `start`, page start 0, `q`, `sort`) for the search route and `DATAVERSE_LIMIT_OFFSET_DIALECT` (`limit`/`offset`, no total) for the versions and files listings. `parse_search_sort` splits `"date:desc"` into the wire `sort`/`order` pair and validates the field; `SEARCH_TYPES`, `SEARCH_ORDERS`, `FILE_ORDER_CRITERIA`, `FILE_ACCESS_STATUSES`, `VERSION_SPECIFIERS`, `validate_metric_name`, `validate_month`, and `validate_exporter` are the local guards. |
| `ids.py` | `normalize_dataverse_alias`, `normalize_dataset_id` / `normalize_file_id` (numeric id or `doi:` persistent id) and `normalize_persistent_id`; the resource `path` of `:persistentId` routes carries the value in a `persistentId` query parameter. |
| `unwrapper.py` | `DataverseUnwrapper`: search keeps records in `data.items`, every other list route answers `data` as a bare array; `item()` returns the `data` object; `total()` reads `data.total_count` and returns `None` for list answers (the versions and files listings report no total). |
| `_async/search.py` | `SearchResource`: `search`/`iterate`/`collect`/`first`/`count` with `type`, `subtree`, `fq`, `metadata_fields`, `show_facets`, `show_entity_ids` (repeating query parameters); `get` is disabled. Sorts validate through `parse_search_sort` before sending. |
| `_async/dataverses.py` | `DataversesResource` (`path="dataverses"`): `get` (with `return_owners`/`return_child_count`), `contents` (unpaged list of children), `facets` (plain names) and `facet_details` (`returnDetails=true`). |
| `_async/datasets.py` | `DatasetsResource` (`path="datasets"`): `get`, `version` (specifier `:latest`/`:draft`/`:latest-published`/`major.minor`, flags `exclude_files`, `exclude_metadata_blocks`, `include_deaccessioned`), `versions` (limit/offset listing), `files` (limit/offset listing of one version with a `filters` mapping validated against `FILE_ORDER_CRITERIA`/`FILE_ACCESS_STATUSES` and known keys), `metadata` (typed blocks of one version), `export` (raw text; persistent id required, exporter validated for path characters). |
| `_async/files.py` | `FilesResource` (`path="files"`): `get` (file metadata entry with `dataFile` nested). The API has no per-file versions route; the literal `/files/{id}/versions` answers 404. |
| `_async/access.py` | `AccessResource`: `datafile` and `dataset` stream downloads to a file path through the core atomic helper (S3 redirects are followed). `datafile` accepts `output_format` (`original`, and the format list), `image_thumb`, and `no_var_header`; `dataset` accepts `output_format`. |
| `models/` | Pydantic v2 models, `extra="allow"` everywhere; typed metadata field values (`typeName`, `multiple`, `typeClass`, `value`) keep the wire shapes, compound values included. `info.py` also holds the metrics answer, the exporter map, and the metadata block definitions. |
| `_sync/*.py` | Generated; never hand-edit. |

## Conventions

- Base URL `https://dataverse.harvard.edu/api/v1/` (Harvard Dataverse by
  default); `base_url=` points the same client at any other installation.
- Public reads need no key. The optional `api_key` settings field
  (`DATAVERSE_API_KEY`, or the `api_key=` constructor argument) sends
  `X-Dataverse-key` via `HeaderAuth`. Write routes are out of scope.
- Identifiers accept the numeric id or the `doi:` persistent id
  (collections take the alias; the literal `root` alias 404s on
  Harvard, whose root alias is `harvard`).
- Per-installation facts (enabled metadata blocks, exporter names,
  licenses, metric availability) are data, never constants.
- The search route pages with `start`/`per_page` (max 1000); the
  versions and files listings page with `limit`/`offset` and report no
  total. Search results carry `entity_id` only with
  `show_entity_ids=true`.
- `/info/metrics` has no listing route; metric names are validated
  locally against the documented shapes (`datasets`, `datasets/bySubject`,
  and so on) and the `monthly`/`toMonth`/`pastDays` suffixes are
  separate arguments.

## Development

Commands live at the workspace root. Package-specific bits: regenerate twins
with `uv run python scripts/unasync.py`, offline suite
with `uv run pytest packages/bibliofabric/tests/dataverse`. To check behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/dataverse/`.

## Testing

`tests/dataverse/_async/` is the source of truth (the generator copies it
to `tests/dataverse/_sync/`, plus hand-written
`tests/dataverse/test_sync_in_event_loop.py`).
Fixtures in `tests/dataverse/fixtures/` are trimmed real payloads.
Offline tests use pytest-httpx and assert the outgoing request shape.

## Known gaps

- Write routes (create/publish datasets, upload files, dataverse
  management, SWORD) are out of scope.
- Routes not wrapped: dirindex, per-file downloadCount, dataTables,
  Make Data Count per-dataset metrics, licenses list, dataset types,
  guestbooks, notifications, mydata, `/api/pids`, harvest management,
  user routes, featured items, and batch download by id list (POST
  `/api/access/datafiles`).
