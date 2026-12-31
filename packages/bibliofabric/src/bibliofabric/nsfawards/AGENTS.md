# bibliofabric.nsfawards: Project Guide

bibliofabric.nsfawards is an async + generated-sync Python client for the NSF
Award Search APIs: the v1 award routes and the v2 lookup routes, both on
`https://api.nsf.gov/services`, plus the fiscal-year award export files of
`https://www.nsf.gov/awardsearch`.

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
NsfAwardsClient / NsfAwardsSyncClient
 ├─ awards    # /v1/awards.json + /v1/awards/{id}.json + /{id}/projectoutcomes.json + /v2/refine
 ├─ lookups   # /v2/{orgNames,states,countries,instruments,congDistCodeByState,*Lookup}
 └─ exports   # /v2/s3/list-files + presigned S3 download
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `NsfAwardsClient(BaseApiClient)`. No credentials (`NoAuth`); constructor takes keyword-only `base_url`, `http_client`, and `mailto`. `_default_headers` sends `Accept: application/json`. Resources are cached properties. |
| `config.py` | `NsfAwardsSettings(BaseApiSettings)`, env prefix `NSFAWARDS_`. Defaults: 2 requests per second, concurrency 2. The API publishes no rate limit; no credential field exists. |
| `dialect.py` | `NSFAWARDS_DIALECT`: offset paging (`offset`, `rpp`), `max_page_size=3000` (live server clamp), `iterate_page_size=2500` (divides the 10,000-record window into whole pages), `max_offset=9999`, `query_param="keyword"`, `sort_param="sortKey"`, `select_param=None`. Also `SORT_FIELDS` and the window constant `NSFAWARDS_MAX_WINDOW=10000`. |
| `_async/resources.py` | `NsfAwardsResource[E]`: overrides `_search_params` to enforce `offset + rpp <= 10000` (the framework checks the offset alone) and `_format_sort` to validate `sortKey` and strip a `:desc` suffix (the API fixes the direction per field). |
| `_async/awards.py` | `AwardsResource`: `search`/`iterate`/`count`/`get`/`exists`/`batch_get` plus `project_outcomes(id)` (same body as `get()` today) and `refine()` (v2 facet buckets, raw v2 field names). `_item_path` adds `.json`; `batch_size = 25` and `_build_batch_params` sends comma-separated `id` values (rejecting other fields with `ConfigurationError`). `exists()` reads the by-id route because the gateway answers every `HEAD` with 200. |
| `_async/lookups.py` | `LookupsResource` (plain class, not `Resource[E]`): code-to-name maps and the `/{query}/{limit}` record searches. Validates lists through cached `TypeAdapter`s; maps through `CodeNameMap`/`CongressionalDistricts` root models. |
| `_async/exports.py` | `ExportsResource` (plain class): `list_files()` validates `S3FileList`; `download(name, dest)` fetches the listing for the presigned URL and streams through `BaseApiClient.download`. |
| `export_zip.py` | `iter_export_awards(path)`: reads a downloaded year zip entry by entry, yielding `ExportAward` records (flat memory use). |
| `unwrapper.py` | `NsfAwardsUnwrapper`: reads `response.award` (list, or one object for by-id), `response.metadata.totalCount`, and raises `APIError` from `serviceNotification` bodies, which arrive with HTTP 200. `item()` raises `NotFoundError` on an empty award list. |
| `filters.py` | `AwardFilters`: the documented v1 criteria as pydantic fields with wire aliases; date fields serialize as `mm/dd/yyyy`; multi-value fields serialize comma-joined. |
| `models.py` | All fields optional, `extra="allow"`. `Award` maps `mm/dd/yyyy` dates, `"true"`/`"false"` flag strings, string amounts, and the upstream typo alias `piMiddeInitial` -> `pi_middle_initial`. `jrnl` is a `JournalArticle` list. The export family (`ExportAward` and children) uses the snake_case export schema; `pgm_ref` stays a raw dict list (shape unverified). |

## Upstream quirks

Documented in `docs/nsfawards/upstream-quirks.md`. The ones that shape the
code: HTTP 200 error bodies (`AwardAPI-00x` service notifications), the
silent `rpp` clamp at 3000 versus the documented cap of 25, the
`offset + rpp <= 10000` window, the `totalCount` display cap of 10,000,
and missing ids answering an empty search envelope instead of 404.

## Conventions

- Base URL `https://api.nsf.gov/services` (the v1 award routes and the v2
  lookup and export-listing routes). No authentication; the export zips
  stream from the presigned S3 URLs of the listing.

## Testing

- Offline tests mock HTTP with pytest-httpx in `tests/nsfawards/_async/`;
  the root `conftest.py` generates the `tests/_sync/` twins before every
  pytest run (not committed). Settings fixtures pass `_env_file=None` and
  every field explicitly.
- Fixtures are trimmed real payloads under `tests/nsfawards/fixtures/`,
  including a real `1960.zip` (5 KB) that `test_exports.py` reads through
  `iter_export_awards`.
- Live checks: the example scripts in
  `packages/bibliofabric/examples/nsfawards/`; the sweep artifacts of the
  build run live under `/tmp/nsfawards_sweep_artifacts/`.
- Gates from the repo root with `uv run`: `pytest
  packages/bibliofabric/tests/nsfawards`, `ruff check`, `ruff format
  --check`, `ty check ...`, `python scripts/unasync.py --check`,
  `mkdocs build --strict`.
