# bibliofabric.figshare: Project Guide

The Figshare client (`bibliofabric.figshare`) is an async + generated-sync
Python client for the Figshare API v2 (`https://api.figshare.com/v2`).

## Architecture

One generic framework layer (bibliofabric) plus a Figshare-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`FigshareSyncClient`, `ArticlesSyncResource`, ...):

```
FigshareClient / FigshareSyncClient      # _async/client.py -> _sync/client.py
 |- articles: ArticlesResource          # _async/articles.py (cached_property)
 |- collections: CollectionsResource    # _async/collections.py (cached_property)
 |- projects: ProjectsResource          # _async/projects.py (cached_property)
 |- categories/licenses/item_types:     # _async/vocabularies.py (cached_property)
 |- altmetric_institutions:             # _async/vocabularies.py (cached_property)
 `- institutions: InstitutionsResource  # _async/vocabularies.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `FigshareClient(BaseApiClient)` on `https://api.figshare.com/v2/` with the default `NullUnwrapper` (list and search bodies are bare JSON arrays; detail bodies are plain objects). Keyword-only `api_token=` overrides the settings value (an explicit `api_token=""` forces anonymous access). Default pace 0.9 req/s, concurrency 4, `uniform_pace_clears_rate_limits=True` (Figshare names no automatic rate limit and asks for under 1 req/s). |
| `dialect.py` | `FIGSHARE_DIALECT` (`page_size` max 1,000, `page` from 1, `search_for` query key, `order`, `order_direction`, `max_offset` 5,000), `SEARCH_BODY_KEYS` (the flat keys of the `POST /articles/search` body), and `ITEM_TYPE_IDS` (dataset is 3; there is no `/datasets` route). |
| `filters.py` | `ArticlesFilter`, `CollectionsFilter`, `ProjectsFilter` mirroring the documented search body keys. |
| `ids.py` | `normalize_id` accepts a bare id, a `10.6084/m9.figshare.*` DOI (with `c.` and `.v1` spellings), `doi.org` URLs, `figshare.com` page URLs for articles and collections, and the UUID ids of 4TU.ResearchData (a bare UUID or a DOI whose last segment is one). |
| `_async/articles.py` | `ArticlesResource` (`path="articles"`, `search_method="POST"`, `_search_path="articles/search"`): `latest()` on the plain `GET /articles` list; `get()` on `/articles/{id}`; `versions()`, `version()`, `version_files()`, `version_embargo()`, `version_confidentiality()`; `files()`, `file()`, `download_file()`, `download()`, `download_version()` (302 redirect chains across `ndownloader.figshare.com` to storage, followed by the core atomic download). |
| `_async/collections.py` | `CollectionsResource` (`search_method="POST"`): list, search, `get()`, `articles()`, `versions()`, `version()`. |
| `_async/projects.py` | `ProjectsResource` (`search_method="POST"`): list, search, `get()`, `articles()`. |
| `_async/vocabularies.py` | `CategoriesResource` (paged), `LicensesResource` and `ItemTypesResource` (`list_all()` on unpaged full lists), `AltmetricInstitutionsResource` (unpaged), and `InstitutionsResource.filter_by()` (`/institutions/{id}/articles/filter-by`, `resource_id` + `filename` required by upstream, unpaged). |
| `config.py` | `FigshareSettings(BaseApiSettings)`, env prefix `FIGSHARE_`, optional `api_token`. |
| `models/` | Pydantic v2 models, `extra="allow"` everywhere (Figshare sends `null` for every absent field). `FigshareFunding` entries accept plain strings. |
| `_sync/*.py` | Generated; never hand-edit. |

## Conventions

- Base URL `https://api.figshare.com/v2/`, or the host of another Figshare installation through `base_url` (`https://data.4tu.nl/v2/` for 4TU.ResearchData).
- Public reads need no credentials. The optional `api_token` settings
  field (`FIGSHARE_API_TOKEN`, or the `api_token=` constructor argument)
  sends `Authorization: token <PAT>` via `HeaderAuth`. Write routes
  (create, update, publish) need the token and stay out of scope.
- No totals: every list and search route answers a bare JSON array, so
  `Page.total` is `None` and `count()` raises `ConfigurationError`.
- The offset wall of 5,000 is checked client-side (`max_offset`) for
  page/offset requests; `iterate()` and `collect()` continue past it by
  chaining the header-only `x-cursor` (`cursor_header` and
  `next_cursor_header` in the dialect).
- Errors raise; `{"message", "code"}` bodies surface as `APIError` /
  `NotFoundError` (upstream `code` is `EntityNotFound` for 404).
- File routes page at 10 by default: `/articles/{id}/files` answered 10
  entries bare and 86 with `page_size=100` for article 8230757 (checked
  2026-12-28). `files()` and `version_files()` walk `page_size=100` until
  a short page, with no page cap.

## Development

Commands live at the workspace root. Package-specific bits: regenerate
twins with `uv run python scripts/unasync.py`, offline suite with
`uv run pytest packages/bibliofabric/tests/figshare`. To check behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/figshare/`.

## Testing

`tests/_async/` is the source of truth (the root `conftest.py` generates the
sync copies in `tests/_sync/` before every pytest run, and they are not
committed; plus hand-written `tests/test_sync_in_event_loop.py`).
Fixtures in `tests/fixtures/` are trimmed real payloads.
Offline tests use pytest-httpx and assert the outgoing request shape.

## Known gaps

- Write routes, `/account/**`, `/token`, `/symplectic/**`, and
  `/institution/hrfeed` are out of scope.
- The OAI-PMH endpoint (`/v2/oai`) is not wrapped.
- The `stats.figshare.com` analytics host is out of scope.
