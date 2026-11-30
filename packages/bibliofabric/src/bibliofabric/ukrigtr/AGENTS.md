# bibliofabric.ukrigtr: Project Guide

bibliofabric.ukrigtr is an async + generated-sync Python client for the GTR-2
API of the UKRI Gateway to Research (`https://gtr.ukri.org/gtr/api/`).

## Architecture

One generic framework layer (bibliofabric) plus a Gateway to Research
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
UkriGtrClient / UkriGtrSyncClient
 ├─ projects       # /projects + /projects/{id} + per-project sub-routes
 ├─ persons        # /persons + /persons/{id}/projects|organisations
 ├─ organisations  # /organisations + /organisations/{id}/funds|persons|projects
 ├─ funds          # /funds + /funds/{id}
 ├─ outcomes       # merged /outcomes + one typed resource per outcome type
 └─ configs        # /configs/{resource} + /examples
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `UkriGtrClient(BaseApiClient)`. No credentials; the constructor takes keyword-only `base_url`, `http_client`, and `mailto`. `_default_headers` sends `Accept: application/vnd.rcuk.gtr.json-v7`; without a versioned Accept header the API answers XML. Resources are cached properties. |
| `_async/resources.py` | `UKRIGTR_API_BASE_URL`, `UKRIGTR_DIALECT` (`p` 1-based pages, `s` 10 to 100, default 20; `iterate()` uses 100; `count()` uses 10 because the API rejects smaller pages), the `sub_page()` helper for sub-route forwarding, `_BoundListResource`, and `UkriGtrResource` (splits `sort` into `sf` plus optional `so` A/D). |
| `_async/projects.py` etc. | One resource module per entity. Sub-route methods (`projects.funds(id)`, `persons.projects(id)`, ...) build a `_BoundListResource` over the quoted sub-path and forward `query`, `sort`, `page`, `page_size`, `on_error`, `failures`, and `params`. |
| `_async/outcomes.py` | `OutcomesResource` (merged `/outcomes`, model `Outcome`) and `OutcomeTypeResource` (one typed route; `for_project(project_id)` returns a copy bound to `/projects/{id}/outcomes/{type}`). Thirteen typed attributes; `exploitations`, `other_research_items`, and `research_databases` raise `ConfigurationError` on access because upstream answers 404 for those routes. |
| `_async/configs.py` | `ConfigsResource.get(name)` (framework `get`, path `configs`) and `examples()` (fetches `/examples` into `ExamplesResponse`). |
| `unwrapper.py` | `GtrUnwrapper` (collection keys `project`/`person`/`organisation`/`fund`; single-entity routes answer the record itself; total is `totalSize`; no cursor) and `GtrOutcomesUnwrapper` (concatenates the per-type lists; reads `totalSize`; also used by typed routes because their envelopes carry the same keys, including the `futherfunding` misspelling). |
| `config.py` | `UkriGtrSettings(BaseApiSettings)`, env prefix `UKRIGTR_`. Defaults: 2 requests per second, concurrency 2. The upstream docs publish no numeric rate limit and ask clients to pace themselves. |
| `models/` | Pydantic v2 models, `extra="allow"`, all fields optional, camelCase aliases. `GtrRecord` carries `id`, `href`, `outcomeid`, `links`, `ext`, and the epoch-millisecond `created`/`updated` (exposed as `created_at`/`updated_at` UTC datetimes). `Outcome` subclasses map one outcome type each. |

## Conventions

- Base URL: `https://gtr.ukri.org/gtr/api/`. All requests are GETs.
- Paging is `p` (1-based) and `s` (10 to 100). A page beyond the last answers
  404. There is no cursor.
- Free text goes through `query=` (the `q` parameter); sorting is
  `sort="pro.sd desc"` (field code plus optional direction, split into `sf`
  and `so`). `client.configs.get("projects")` documents the field codes.
- Sub-route ids are URL-quoted; ids are case-insensitive upstream.
- Upstream quirks are documented in `docs/ukrigtr/upstream-quirks.md`.
- stdlib logging only; errors raise bibliofabric exceptions.

## Testing

- Offline tests mock HTTP with pytest-httpx; every request needs a registered
  response. They run once in `tests/ukrigtr/` (no I/O) and in both variants
  under `tests/ukrigtr/_async/` and `tests/ukrigtr/_sync/` (the root
  `conftest.py` generates `tests/_sync/` before every pytest run; the copies
  are not committed).
- `tests/ukrigtr/fixtures/` holds trimmed real-API payloads; the builders in
  `tests/ukrigtr/conftest.py` assemble the bulk envelopes.
- Verify against the live API with the example scripts in
  `packages/bibliofabric/examples/ukrigtr/`.
- Gate commands run from the repo root with `uv run` and no `PYTHONPATH`:
  `uv run pytest packages/bibliofabric/tests/ukrigtr -q`,
  `uv run ruff check`, `uv run ruff format --check`,
  `uv run ty check ...`, `uv run python scripts/unasync.py --check`,
  `uv run mkdocs build --strict`.
