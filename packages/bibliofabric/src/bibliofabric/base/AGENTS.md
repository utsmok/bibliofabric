# bibliofabric.base: Project Guide

bibliofabric.base is an async + generated-sync Python client for the BASE
HTTP interface (`BaseHttpSearchInterface.fcgi` at `https://api.base-search.net`).

## Architecture

One generic framework layer (bibliofabric) plus a BASE-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
BaseClient / BaseSyncClient
 ├─ documents      # func=PerformSearch: search, iterate, count, get, exists
 └─ repositories   # func=ListRepositories + func=ListProfile (unpaged)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `BaseClient(BaseApiClient)`. Credential-gated API: `api_key` (settings `BASE_API_KEY`, constructor keyword `api_key=`) becomes a `QueryParameterAuth("apikey", ...)` strategy, which sends and redacts the key; no key means `NoAuth`. `_parse_body` decodes the Solr XML answer through `decode_xml` and `solr.parse_search_response`; the client always reads XML and sends no `format` parameter. `_default_headers` sends `Accept: application/xml`. Resources are cached properties. |
| `_async/resources.py` | `BaseResource[E]`: sends `func=PerformSearch` with every list request, maps `filters` to `f_<field>` facet-refinement parameters, and formats `sort` as `sortby=<field> asc|desc` against `SORT_FIELDS` (`dchdate`, `dccreator`, `dctitle`, `dcoa`, `dcyear`). |
| `_async/documents.py` | `DocumentsResource`. Framework search over `BASE_DIALECT` (offset paging, `hits` cap 125, `offset` cap 999, `count()` sends `hits=0`). `get(id)` resolves `query=dcdocid:<id>` with `hits=1` because the interface has no per-record route; an empty result raises `NotFoundError`. `exists()` reuses `get()` (a `HEAD` probe would hit an error body). `batch_size = 0` disables `batch_get`. Facets and the `coll`, `target`, `boost`, `facets`, `facet_limit`, `facet_sort` parameters go through `params=` and surface in `Page.meta` (`responseHeader`, `start`, `maxScore`, `facet_counts`). |
| `_async/repositories.py` | `RepositoriesResource`, a plain client-scoped class (the raid `ServicePointsResource` pattern). `list(coll=None)` reads the unpaged `ListRepositories` XML; `profile(target)` reads `ListProfile`. Both validate through `validate_model` with the request and response attached. The method is named `list` (not `all`) after the raid precedent; inside the class body, `list[...]` annotations would resolve to the method, so the helper avoided them. |
| `dialect.py` | Constants: `BASE_API_BASE_URL`, `BASE_SEARCH_PATH` (both resources share the single script path; `func` selects the method), `BASE_DIALECT` (offset paging, `hits` 0 to 125, `offset` 0 to 999, `sortby`, `query`, `fields`, `count_page_size=0`), `SORT_FIELDS`, `FACET_FIELDS`. |
| `solr.py` | Pure parsers (no sync twin): `parse_search_response` turns the Solr XML tree into `{"responseHeader", "response": {"numFound", "start", "maxScore", "docs"}, "facet_counts", ...}` and raises `APIError` on an `<error>` root; `parse_repository_list` and `parse_repository_profile` read the plain repository trees. |
| `unwrapper.py` | `BaseUnwrapper` (plain module, no sync twin): `results` reads `response.docs`, `total` reads `numFound`, `next_cursor` is always `None` (offset paging), `meta` keeps `responseHeader`, `start`, `maxScore`, and `facet_counts`. |
| `config.py` | `BaseSettings(BaseApiSettings)`, env prefix `BASE_`. Defaults: 1 request per second (the documented 1 QPS limit), concurrency 1, `api_key: SecretStr | None`. |
| `models/` | Pydantic v2 models, `extra="allow"`, camelCase wire aliases. `Document` (the search record; `dcdocid` becomes `id`, `dcoa` keeps 0/1/2 as `open_access`), `Repository` (`ListRepositories` entry), `RepositoryProfile` (`ListProfile` counts). |

## Conventions

- The class prefix `Base` is the module name in CapWords, fixed by the
  project owner. `BaseClient` and `BaseSettings` are the client's names;
  the core classes are `BaseApiClient` and `BaseApiSettings`, and the
  generator's `CORE_CLASS_NAMES` keeps the two apart in the twins
  (`BaseApiClient` becomes `BaseApiSyncClient`, `BaseClient` becomes
  `BaseSyncClient`). The client-scoped resource base is `BaseResource`
  (`BaseSyncResource` in the twin), following the `<Source>Resource`
  rule.
- Base URL `https://api.base-search.net`; route path
  `/cgi-bin/BaseHttpSearchInterface.fcgi` (`BASE_SEARCH_PATH`).
- The interface pages by `offset` (0 to 999), so iteration reaches about
  the first 1000 records per query and then raises `ConfigurationError`;
  the quirks page says so. `iterate_page_size` is 125 to spend the window
  on few requests.
- Dates parse as pydantic datetimes: `dchdate` keeps its UTC timestamp,
  `activation_date` arrives as a date-only string and becomes a naive
  datetime.
- The client is built from the BASE Interface Guide (v1.27 and the
  developer page); no live check ran, because access needs a whitelisted
  IP or an apikey. The example scripts are the live checks for whoever
  holds credentials.
- stdlib logging only; errors raise bibliofabric exceptions.

## Testing

- Offline tests mock HTTP with pytest-httpx; every request needs a
  registered response, so none reach the real (gated) API. They run once in
  `tests/` (no I/O) and in both variants under `tests/_async/` and
  `tests/_sync/` (the root `conftest.py` generates `tests/_sync/` before
  every pytest run; the copies are not committed).
- Fixtures under `tests/base/fixtures/` are XML files shaped after the
  examples in the Interface Guide; comments in each file name what came
  from the guide and what was composed to cover documented fields the
  examples omit. pytest-httpx matches without a `url=` filter, because the
  framework always sends `offset=0`, which would break exact URL matches.
- Settings are built with every field explicit
  (`BaseSettings(_env_file=None, api_key=None)`), so exported `BASE_`
  variables cannot change behavior under test; the suite runs green with
  and without `BASE_API_KEY` exported.
- Gate commands run from the repo root with `uv run` and no `PYTHONPATH`:
  `uv run pytest packages/bibliofabric/tests/base -q`,
  `uv run ruff check` and `uv run ruff format` on the package sources,
  tests, and examples, `uv run ty check packages/bibliofabric/src
  packages/bibliofabric/tests packages/bibliofabric/examples`,
  `uv run python scripts/unasync.py --check`,
  `uv run mkdocs build --strict`.

## Known gaps

- The JSON answer format (`format=json`) is not wrapped: the guide shows no
  JSON example, and no live check ran. The client reads XML only.
- The XML answers are documented shapes, not observed responses; field
  types (which fields arrive as lists, which as scalars) follow the guide's
  example and field table and may differ in detail on the live API.
- The guide lists `No results found!` among error messages without saying
  whether an empty result arrives as an error body or as `numFound="0"`;
  the client treats `numFound="0"` as an empty page.
