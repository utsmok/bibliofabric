# bibliofabric.clinicaltrials: Project Guide

The ClinicalTrials.gov client (`bibliofabric.clinicaltrials`) is an async +
generated-sync Python client for the ClinicalTrials.gov Data API v2.

## Architecture

One generic framework layer (bibliofabric) plus a client-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`ClinicalTrialsSyncClient`,
`StudiesSyncResource`, `StatsSyncResource`):

```
ClinicalTrialsClient / ClinicalTrialsSyncClient   # _async/client.py -> _sync/client.py
 ├─ studies                              # _async/resources.py (cached_property)
 └─ stats                                # _async/resources.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `ClinicalTrialsClient(BaseApiClient)`. No credentials. Keyword-only `mailto=` puts a contact address in the `User-Agent`. `_default_headers` sends `Accept: application/json`. `version()` reads `GET /version`. Exposes `studies` and `stats` as cached properties. |
| `dialect.py` | Constants. `CTG_API_BASE_URL`, `MAX_PAGE_SIZE` (1,000; upstream coerces larger values down), `FIELD_STATS_TYPES`, `NCT_ID_PATTERN`, and `CTG_DIALECT`: cursor paging through `pageToken` with `cursor_start=None` (the first request omits the parameter), `query.term` as the free-text parameter, `fields` as the select parameter, no page numbers. |
| `_async/resources.py` | `StudiesResource` and `StatsResource`. `StudiesResource` overrides `_normalize_id` (accepts any letter case, leading zeros, and study URLs; rejects non-NCT ids before a request happens), `_default_params` (`countTotal=true` so pages and `count()` carry totals), `_record_keys` (the NCT id nested in `protocolSection`), `_build_batch_params` (`filter.ids` as a pipe-joined OR list), and `_search_params` (routes NCT-id-only `query.*` parameters into `filter.ids` whenever any non-ID filter is present, intersecting with an existing `filter.ids` if set). `metadata()`, `search_areas()`, and `enums()` read the sibling `/studies/*` routes; `download_csv()` applies the same NCT-id filter routing, walks `format=csv` pages through the `x-next-page-token` response header, and writes rows to a `.part` file that replaces `dest` at the end. `StatsResource` is a plain helper (no search) reading `/stats/size`, `/stats/field/values`, and `/stats/field/sizes`. |
| `unwrapper.py` | `ClinicalTrialsUnwrapper`: `studies` list, bare single-study objects, `totalCount`, `nextPageToken`, and an empty `meta` (the envelope carries nothing else). |
| `filters.py` | `StudyFilters` with the upstream parameter names as aliases (`query.cond`, `filter.advanced`, `postFilter.overallStatus`, `aggFilters`, `geoDecay`, ...), `extra="allow"`. Sequences join with commas (upstream reads commas and pipes as OR). |
| `models/` | Pydantic v2 models (`extra="allow"`, `populate_by_name=True`, camelCase aliases, SafeStr/SafeList coercion), derived from the upstream OpenAPI 3.0 document: `models/study.py` for the study record (83 classes), `models/meta.py` for metadata, search areas, enums, stats, version, and the `*List` root models. `study.py` and `meta.py` state their derivation in the module docstring; tune in place. |
| `config.py` | `ClinicalTrialsSettings(BaseApiSettings)`, env prefix `CLINICALTRIALS_`, `.env` support. Defaults: 0.5 requests per second (one every 2 seconds), concurrency 2. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |

## Conventions

- Base URL `https://clinicaltrials.gov/api/v2`. No authentication; the data
  is United States public domain. Documented budget: about 50 requests per
  minute per IP; the default pace (one every 2 seconds) stays inside it.
- Cursor paging only. `query=` maps to the `query.term` basic search area;
  `StudyFilters` carries the other `query.*`, `filter.*`, `postFilter.*`,
  `aggFilters`, and `geoDecay` parameters. `select=` maps to `fields`.
- `countTotal=true` travels with every list request, so `page.total` and
  `count()` report totals; the API ignores the parameter on continuation
  pages. The CSV download opts out (it needs no total).
- Errors are `text/plain`: unknown parameters and unknown field names both
  answer 400 with a backtick-quoted name in the body.
- Enum values are UPPER_SNAKE strings (`RECRUITING`, `PHASE3`, `ACTUAL`);
  `/studies/enums` and `/studies/search-areas` list them, and the client
  keeps them as strings so new values never break parsing.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package
specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/clinicaltrials`. To check
behavior against the real API, run the example scripts in
`packages/bibliofabric/examples/clinicaltrials/`.

## Testing

`tests/clinicaltrials/_async/` is the source of truth; the root
`conftest.py` generates the sync twins under `tests/clinicaltrials/_sync/`
before every pytest run, and they are not committed.
`test_request_shape.py` asserts outgoing paths, parameters, paging tokens,
and guards with pytest-httpx; `test_parsing.py` validates trimmed real
payloads from `tests/fixtures/` against the models. Settings in tests are
built explicit (`ClinicalTrialsSettings(_env_file=None, ...)`), so the
suite never depends on the shell or `.env`.

## Known gaps

- `format=csv` on `GET /studies/{nctId}` and the `json.zip`, `fhir.json`,
  and `ris` formats of the single-study route are not wrapped: they are
  alternate renderings of the record `get()` already returns.
- `markupFormat` has no dedicated keyword; pass
  `params={"markupFormat": "legacy"}`.
- The data-archive dumps (full-corpus zip files) are not wrapped; the API
  serves the same records.
