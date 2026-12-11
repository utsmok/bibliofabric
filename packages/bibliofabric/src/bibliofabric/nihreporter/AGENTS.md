# bibliofabric.nihreporter: Project Guide

The NIH RePORTER client (`bibliofabric.nihreporter`) is an async +
generated-sync Python client for the NIH RePORTER API v2
(https://api.reporter.nih.gov/v2).

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`NihReporterSyncClient`,
`ProjectsSyncResource`, `PublicationsSyncResource`):

```
NihReporterClient / NihReporterSyncClient
 ├─ projects        # _async/projects.py -> _sync/projects.py
 └─ publications    # _async/publications.py -> _sync/publications.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `NihReporterClient(BaseApiClient)` with `NihReporterUnwrapper`, `Accept: application/json`, cached resource properties. No credentials, ever. |
| `config.py` | `NihReporterSettings`, env prefix `NIHREPORTER_`, defaults 1 request per second and concurrency 1 (the rate the NIH API site recommends). |
| `dialect.py` | `NIHREPORTER_DIALECT` (POST paging through top-level `offset`/`limit`, page size 1 to 500, offset caps 9,999 publications and 14,999 projects) and `PROJECTS_DIALECT` with the deeper cap. `PAYLOAD_TOP_LEVEL_KEYS` names the keys that stay outside `criteria`. |
| `unwrapper.py` | `NihReporterUnwrapper`: `results`/`meta.total` out of the `{"meta": ..., "results": [...]}` envelope; no cursors. |
| `_async/resources.py` | `NihReporterResource` base: `search_method="POST"`, JSON-native filter serialization (`_build_filter_params`), `sort` split into `sort_field`/`sort_order` (`_format_sort`), criteria nesting (`_build_search_body`), `select=` as an `include_fields` list (`_search_params`), batch field to criteria-key mapping (`_build_batch_params`). |
| `_async/projects.py` | `ProjectsResource` (`/v2/projects/search`), dialect with the 14,999 offset cap, batch by `appl_id`. |
| `_async/publications.py` | `PublicationsResource` (`/v2/publications/search`), batch by `pmid` or `core_project_num`, one id per request (`batch_size = 1`). |
| `filters.py` | `ProjectFilters` and `PublicationFilters` with the nested criterion models. Names match the snake_case wire keys, so no aliases. |
| `models.py` | `Project` and `Publication` plus the nested record models; `Publication` aliases the camelCase wire keys (`coreproject`, `applid`). |

## Conventions

- Both routes are POST searches; every non paging key of the query moves
  under `criteria`. Values travel as native JSON (arrays stay arrays,
  booleans stay booleans), never joined strings.
- `get()` and `exists()` are `unsupported_operation` on both resources: the
  API has no single-record route. `batch_get()` reads through the search
  route via `_batch_criteria_keys`; an unmapped field raises
  `ConfigurationError`, because unknown criteria keys are silently ignored
  upstream. Publications batch by `pmid` or `core_project_num` only, one id
  per request, since the `appl_ids` criterion of the publications route
  matches a whole project family and the records sort by `coreproject desc`.
- `sort=` takes `"field"` or `"field:desc"`; one field only. Without a
  direction, `sort_order` is omitted and the API defaults to ascending.
- Unknown criteria keys are silently ignored upstream, so the filter models
  are the safety net; the nested `publications_search` criterion of the
  OpenAPI document is ignored by the live API and is not typed.
- `select=` sends an `include_fields` JSON array of the CamelCase route
  property names (`ApplId`, `ProjectNum`); records come back snake_case.
- Settings: `NihReporterSettings`, env prefix `NIHREPORTER_`, 1 request per
  second, concurrency 1, no credentials.

- Base URL `https://api.reporter.nih.gov/v2`; both routes are POST
  searches under it (`/projects/search`, `/publications/search`).

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate twins with
`uv run python scripts/unasync.py` and run the offline suite with
`uv run pytest packages/bibliofabric/tests/nihreporter`. To verify behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/nihreporter/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the
`tests/_sync/` twins before every pytest run, and they are not committed.
pytest-httpx carries the responses; request-shape tests assert the JSON body
(`criteria` nesting, top-level `offset`/`limit`/`include_fields`/
`sort_field`/`sort_order`). Real payloads trimmed to one record live in
`tests/fixtures/`. Offline model tests sit directly under `tests/`.

## Upstream quirks

See `docs/nihreporter/upstream-quirks.md`. The two that matter most: the
per-route offset caps (9,999 publications, 14,999 projects) enforced with
400 answers, and deep-offset project queries being slow enough to time out.
