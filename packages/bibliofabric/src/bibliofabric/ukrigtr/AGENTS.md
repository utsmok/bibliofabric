# bibliofabric.ukrigtr: Project Guide

bibliofabric.ukrigtr is an async + generated-sync Python client for the UKRI
Gateway to Research: the wrapped GTR-2 API (`https://gtr.ukri.org/gtr/api/`)
and the newer GTR-3 service (`https://gtr.ukri.org/api/v3`) under
`client.v3`.

The GTR-2 API was retired by UKRI in December 2026 and answers 410 on every
route. `_map_error` on the client maps every 410 from a non-v3 route to
`RetiredApiError`, whose message names `client.v3`; v3 requests keep the
status they answered. The GTR-2 resources below remain until their removal
is decided; do not extend them.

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
| `_async/resources.py` | `UKRIGTR_API_BASE_URL`, `UKRIGTR_DIALECT` (`p` 1-based pages, `s` 10 to 100 through `min_page_size` 10 and `max_page_size` 100, default 20; `iterate()` uses 100; `count()` uses 10 because the API rejects smaller pages), the `sub_page()` helper for sub-route forwarding, `_BoundListResource`, and `UkriGtrResource` (splits `sort` into `sf` plus optional `so` A/D). |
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

## GTR-3

The `v3` cached property of the client returns a `GtrV3` namespace (`SyncGtrV3`
in `_sync`) with `awards`, `persons`, `organisations`, `outcomes`, and
`metadata()` for `/gtrmetadata`. The API documents itself in an OpenAPI file
at `https://gtr.ukri.org/openapi.yaml` (10 routes); UKRI's usage pages link it
from `https://gtr.ukri.org/swagger`.

| File(s) | Role |
|---|---|
| `_async/v3.py` | `UKRIGTR_V3_API_PATH` (`/api/v3`), `V3_HEADERS` (`Accept: application/json`, because the API answers 406 to the GTR-2 Accept header), `UKRIGTR_V3_DIALECT` (`page` 1-based, `size` 20 to 100 through `min_page_size` 20, default 20; `iterate()` uses 100; `count()` uses 20), `GtrV3Resource` (v3 unwrapper, repeated-parameter filter serialization, `sortfield`/`sortorder` split, `get(id, idtype=...)` with per-resource `_ID_TYPES`, header-carrying `get`/`exists`), the four resources, and `GtrV3`. |
| `_async/v3.py` URL building | `_v3_url()` absolutizes every v3 path against the origin of the client base URL, because `/api/v3/...` sits outside the `/gtr/api` prefix and must not ride the client base. |
| `filters.py` | `V3AwardFilters`, `V3OrganisationFilters`, `V3OutcomeFilters` (populated by name, serialized by alias as repeated query parameters; `extra="allow"` so unknown upstream facets pass through; the API ORs repeated values and reads a comma-joined value as one literal). |
| `v3unwrapper.py` | `GtrV3Unwrapper`: bulk envelopes carry `paging`/`totals`/`facets`/`common` plus one entity list (`awardList` entries wrap their record under `awardListItem` with an optional `entityLink`); detail envelopes merge the `*ListItem` record with the sibling detail blocks (minus `common`); outcome details nest under `outcomeDetails.outcomeListItem`; a `page` beyond `paging.totalPages` reads as an empty page because upstream answers such windows with arbitrary records. |

Testing and docs follow the GTR-2 conventions: v3 fixtures live in
`tests/ukrigtr/fixtures/v3_*.json` (trimmed real payloads), the offline tests
in `tests/ukrigtr/_async/test_v3.py`, and the live check is
`packages/bibliofabric/examples/ukrigtr/v3_quickstart.py`. The how-to page is
`docs/ukrigtr/v3.md`, and the quirks live under "GTR-3" in
`docs/ukrigtr/upstream-quirks.md`.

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
