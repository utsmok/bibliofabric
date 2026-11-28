# Changelog

All notable changes to europaea are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial client for the Europe PMC REST web services: `EuropaeaClient`
  with the `search` resource (query, cursor paging, sort, synonym, result
  types, index terms), the `articles` resource (records, JATS full text,
  book XML, supplementary files, references, citations, database links, data
  links, labs links, evaluations), the `annotations` resource (by article
  ids, entity, provider, relationship, section and type), the `grants`
  resource (Grist API), the `profiles` resource (`/profile`, `/fields`), and
  the `preprints` resource (search scoped to `SRC:PPR`).
- Generated sync twin: `EuropaeaSyncClient` with the same resources.
- `SearchClient.search_post()` and `SearchClient.iterate_post()` for the
  `POST /searchPOST` route (form-encoded body, cursor paging) and
  `ArticlesClient.status_updates()` for the `POST /status-update-search`
  article status monitor, with typed `StatusUpdateResponse` models.
- Pydantic models for search results, article records, references and
  citations, database and data links, annotations, grant records, and
  profile counts.
- Exported from the package root: `ProfilesSyncClient`, the status models
  (`StatusUpdateResponse`, `StatusUpdateRequest`, `StatusUpdateArticle`,
  `StatusUpdateLink`, `StatusUpdateMetrics`, `StatusNotFound`,
  `ArticleStatusInput`), `ProfileRequest`, `AuthorIdList`, `DataLinksTag`,
  `DataLinksTagsList`, `Subset`, `SubsetList`, and `MeshQualifierList`.
- `SearchClient.iterate_post()` accepts `on_page(page_number, next_cursor)`.

### Changed

- `result_type` accepts only `idlist`, `lite`, and `core` (`json`, `xml`,
  and `dc` were never valid `resultType` values; `format=json` is a separate
  parameter). The route answers an invalid `resultType` with HTTP 200 and an
  XML `errorBean` body, which the client raises as `APIError`.
- A `sort` sequence such as `["CITED", "desc"]` is joined with a space, the
  separator the API expects, instead of a comma.
- `search_post()`, `iterate_post()`, and `GrantsClient.iterate()` validate
  `on_error` and `limit`: `limit=0` sends no request and a negative `limit`
  raises `ConfigurationError`.
- `PreprintsClient` applies the `SRC:PPR` scope on every entry point,
  including `count()`, `search_post()`, and `iterate_post()`; the caller
  query is parenthesized so `OR` branches cannot escape the scope.
- `GrantsClient.iterate()` is a real iterator that yields `GrantRecord`s;
  `limit` now counts records instead of pages.
- `SearchResult.author_id_list` parses the wire shape
  `{"authorId": [...]}` through the new `AuthorIdList` model.
- `LinkTarget.publisher` reads the `Publisher` key, and `DataLinkList`
  keeps unknown keys (`extra="allow"`).
- `EuropaeaUnwrapper` lives in a plain `europaea/unwrapper.py` module shared
  by both client variants, and `Page.meta` no longer leaks the raw
  `databaseLinkList` payload.

### Fixed

- The `ArticlesClient` inherited entry points that the `/article` path
  cannot serve (`search`, `iterate`, `collect`, `first`, `count`) raise
  `ConfigurationError` instead of `AttributeError`.
- Article ids that are blank raise `ConfigurationError`, and id segments
  are percent-encoded into request paths.
- A JATS document that merely contains a `message` element no longer raises
  a false-positive `NotFoundError`; only the `<fullTextXMLBean>` error
  wrapper root does.
- `AnnotationsClient.by_article_ids()` raises `APIError` (response
  attached) on a non-list JSON body instead of returning `[]`.
- `AnnotationsClient.by_section()` accepts `sub_type` alone as its required
  filter.
- The grants (Grist) requests never send a `?` query string; extra
  parameters are glued into the query path, as the route requires.
- Every `validate_model()` call attaches `request` and `response`, so
  `ValidationError` carries the HTTP context of the failed call.
- `SearchClient.get()` and `SearchClient.exists()` raise
  `ConfigurationError` instead of sending requests to `/search/{id}`, a
  path the API does not serve; fetch a single record through
  `ArticlesClient.get()` (works for preprints with a `PPR:` id).
