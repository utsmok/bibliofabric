# bibliofabric.europepmc: Project Guide

bibliofabric.europepmc is an async + generated-sync Python client for the Europe PMC
REST web services (plus the annotations API and the grants Grist API).

## Architecture

One generic framework layer (bibliofabric) plus a Europe PMC-specific
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
EuropePmcClient / EuropePmcSyncClient
 ├─ search        # /search + /fields (cursor paging)
 ├─ articles      # /article/{source}/{id} and the per-article routes
 ├─ annotations   # https://www.ebi.ac.uk/europepmc/annotations_api
 ├─ grants        # https://www.ebi.ac.uk/europepmc/GristAPI/rest/get
 ├─ profiles      # /profile + /fields
 └─ preprints     # /search scoped to SRC:PPR
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `EuropePmcClient(BaseApiClient)`. No credentials; the constructor takes keyword-only `base_url`, `http_client`, and `mailto` (an explicit `mailto` wins over the settings value). `default_headers` sends `Accept: application/json`; the XML routes and the Grist API override it per request. Resources are cached properties. |
| `_async/resources.py` | `EUROPEPMC_API_BASE_URL`, `ANNOTATIONS_API_BASE_URL`, `GRIST_API_BASE_URL`, the two `QueryDialect` instances (cursor search dialect and page-numbered list dialect, `pageSize` cap 1000), and `EuropePmcResource` (adds `format=json` to every search request). |
| `_async/search.py` | `SearchResource`: `search` and `iterate` gain `result_type` (`idlist`, `lite`, `core`) and `synonym`; a `sort` sequence is joined with a space and checked against the known sort fields; `search_post()` and `iterate_post()` validate `on_error`; `iterate_post()` takes `on_page`, sends no request for `limit=0`, and rejects `limit<0`; `fields()` returns the `/fields` terms. `get`, `exists`, and `batch_get` are `unsupported_operation` with `use=` hints naming `client.articles` and the `EXT_ID:` query (Europe PMC serves no `/search/{id}` route and no multi-id route). An invalid `resultType` answers HTTP 200 with an XML `errorBean` body, which `parse_json` turns into `APIError`. |
| `_async/articles.py` | `ArticlesResource`: `get("MED:23903748")` (core record), `full_text_xml`, `book_xml` (both return `XmlDocument`), `supplementary_files` (ZIP bytes), `references`, `citations`, `database_links` (paged via the framework), `data_links`, `labs_links`, `evaluations`, and `exists()` through `GET` (the gateway answers `HEAD` with 200 whether the article exists, checked 2026-11-29). The `/article` path serves no query route, so `search`, `iterate`, `collect`, `first`, and `count` are `unsupported_operation` with `use=` hints naming `client.search`, and `batch_size` is 0 (the framework `batch_get` error names `get()` per id). Every id-carrying method rejects blank ids with `ConfigurationError` and percent-encodes its path segments. `split_article_id()` parses combined ids, bare `PMC` accessions (mapped to source `PMC`), and copied article URLs (europepmc.org article and abstract links, PubMed links to source `MED`, PubMed Central links to source `PMC`). A miss on the XML routes answers HTTP 200 with a `<fullTextXMLBean>` wrapper document; the client matches that root element and raises `NotFoundError`. |
| `_async/annotations.py` | `AnnotationsResource` against the separate annotations API: `by_article_ids` (returns a list; a non-list JSON body raises `APIError` with the response attached), `by_entity`, `by_provider`, `by_relationship`, `by_section` (each returns an `AnnotationPage`; a repeated negative cursor means exhaustion and maps to `next_cursor_mark=None`; the `by_section` guard needs `type`, `sub_type`, or `section`). |
| `_async/grants.py` | `GrantsResource` against the Grist API. The parameters are glued to the query path (`get/query=malaria&format=json&page=2`); with a `?` query string the route content-negotiates and answers 406 for `Accept: application/json`, so extra parameters go into the path too. `search()` returns the typed envelope, `iterate()` is a real iterator yielding `GrantRecord`s; `limit` counts records, `limit=0` sends no request. |
| `_async/profiles.py` | `ProfilesResource.profile()` (single response, not paged) and `.fields()`. |
| `_async/preprints.py` | `PreprintsResource` subclasses `SearchResource` and scopes every entry point (`search`, `iterate`, `count`, `search_post`, and `iterate_post` through `search_post`) to `SRC:PPR`, parenthesizing the caller query unconditionally. `get()` and `exists()` fetch one preprint through the article route with the `PPR` source (`_ppr_id()` normalizes bare, combined, and URL forms and rejects other sources); `batch_get` is `unsupported_operation` naming `get()` per id. |
| `unwrapper.py` | `EuropePmcUnwrapper` (plain module, no sync twin): reads `resultList.result`, `referenceList.reference`, `citationList.citation`, `databaseLinkList.databaseLink`, `hitCount`, and `nextCursorMark` (a repeated cursor means exhaustion, which the framework cursor iteration already stops on). `item()` unwraps the `result` key of `/article/{source}/{id}`; `meta()` drops the list wrappers and `hitCount`. |
| `config.py` | `EuropePmcSettings(BaseApiSettings)`, env prefix `EUROPEPMC_`. Defaults: 3 requests per second, concurrency 2, timeout 30 (the framework default; a search can take about ten seconds). The documentation publishes no rate limit. |
| `models/` | Pydantic v2 models, `extra="allow"`, camelCase aliases, `populate_by_name` where a key is not a valid identifier. |

## Conventions

- Base URLs: REST `https://www.ebi.ac.uk/europepmc/webservices/rest`,
  annotations `https://www.ebi.ac.uk/europepmc/annotations_api`,
  Grist `https://www.ebi.ac.uk/europepmc/GristAPI/rest/get`.
- Every JSON route sends `format=json`. XML answers are returned as text in
  `XmlDocument`; typed JATS parsing is out of scope.
- Combined article ids use `SOURCE:ID` (`MED:23903748`, `PMC:PMC4221854`);
  the XML and supplementary routes take bare ids (`PMC13810549`, `NBK32884`).
- Search pages with `cursorMark` tokens (`pageSize` at most 1000). References
  and citations page with `page` and `pageSize`.
- Live facts and dates live in `docs/europepmc/upstream-quirks.md`.
- stdlib logging only; errors raise bibliofabric exceptions.

## Testing

- Offline tests mock HTTP with pytest-httpx; every request needs a registered
  response. They run once in `tests/` (no I/O) and in both variants under
  `tests/_async/` and the generated `tests/_sync/`.
- Live smoke tests: `tests/_async/test_live_api.py` with the `live_api`
  marker. They stay small (about 15 requests) to respect the shared host.
- Gate commands run from the repo root with `uv run` and no `PYTHONPATH`:
  `uv run pytest packages/bibliofabric/tests/europepmc -q` (also with the `EUROPEPMC_`
  variables of `.env` exported), `uv run ruff check` and
  `uv run ruff format` on the package sources, tests, and the
  `docs/europepmc` pages, `uv run ty check packages/bibliofabric/src/bibliofabric/europepmc
  packages/bibliofabric/tests/europepmc`, `uv run python scripts/unasync.py --check`,
  `uv run mkdocs build --strict`, and
  `uv run pytest packages/bibliofabric/tests/europepmc -m live_api` for the live tests.
