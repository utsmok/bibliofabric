# bibliofabric.ukrigtr: Project Guide

bibliofabric.ukrigtr is an async + generated-sync Python client for the UKRI
Gateway to Research GTR-3 API (`https://gtr.ukri.org/api/v3`), exposed solely
under `client.v3`.

The retired GTR-2 API (`https://gtr.ukri.org/gtr/api/`) and its resource
modules were deleted in 0.24.0 (BF-19).

## Architecture

One generic framework layer (bibliofabric) plus a Gateway to Research GTR-3
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
UkriGtrClient / UkriGtrSyncClient
 └─ v3 (GtrV3 / SyncGtrV3)
     ├─ awards         # /api/v3/awards + /api/v3/awards/{id}/outcomes
     ├─ persons        # /api/v3/persons
     ├─ organisations  # /api/v3/organisations
     ├─ outcomes       # /api/v3/outcomes
     └─ metadata()     # /api/v3/gtrmetadata
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `UkriGtrClient(BaseApiClient)`. Defines `UKRIGTR_API_BASE_URL` (`https://gtr.ukri.org/api/v3`). No credentials; sends `Accept: application/json`. Exposes `client.v3`. |
| `_async/v3.py` | `UKRIGTR_V3_API_PATH` (`/api/v3`), `V3_HEADERS`, `UKRIGTR_V3_DIALECT`, `GtrV3Resource`, the four resources, and `GtrV3`. |
| `filters.py` | `V3AwardFilters`, `V3OrganisationFilters`, `V3OutcomeFilters` (serialized as repeated query parameters; `extra="allow"`). |
| `v3unwrapper.py` | `GtrV3Unwrapper` for bulk and detail GTR-3 envelopes. |
| `config.py` | `UkriGtrSettings(BaseApiSettings)`, env prefix `UKRIGTR_`. Defaults: 2 req/s, concurrency 2. |
| `models/v3.py` | Pydantic v2 models for GTR-3 records and dataset metadata. |

## Testing

- Offline tests mock HTTP with pytest-httpx under `tests/ukrigtr/_async/` and
  generated `tests/ukrigtr/_sync/`.
- Gate commands run from the repo root with `uv run` and no `PYTHONPATH`:
  `uv run pytest packages/bibliofabric/tests/ukrigtr -q`,
  `uv run ruff check`, `uv run ruff format --check`,
  `uv run ty check ...`, `uv run python scripts/unasync.py --check`,
  `uv run mkdocs build --strict`.
