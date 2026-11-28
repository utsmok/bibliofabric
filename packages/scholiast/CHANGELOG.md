# Changelog

All notable changes to scholiast are documented here. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
the project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial client for the Semantic Scholar APIs: `ScholiastClient`
  with the `papers` resource (get by every id form, `search`,
  `bulk_search`, `bulk_iterate`, `batch`, `citations`, `references`,
  `authors`, `autocomplete`, `search_match`), the `authors` resource
  (`get`, `search`, `papers`, `batch`), `recommendations` (`for_paper`,
  `for_list`), `datasets` (`releases`, `release`, `latest`, `dataset`,
  `diffs`), `snippets` (`search`), and `patents` (`get`, `search`,
  `outbound_citations`).
- Generated sync twin: `ScholiastSyncClient` with the same
  resource clients.
- Pydantic models for papers, authors, citations, references, embeddings,
  tldrs, snippets, patents, recommendations, and dataset releases, with
  `extra="allow"` so new upstream fields survive.
- Optional API key support: `SCHOLIAST_API_KEY` travels as the
  `x-api-key` header; keyless callers use the shared anonymous pool.
- Default pacing of 1 request per second with concurrency 1, matching the
  published per-key limit and the contended anonymous pool.
- Every route percent-encodes the paper, author, or patent id as one path
  segment, so all id forms (including `URL:` ids) work on the sub-list
  routes too. A blank id raises `ConfigurationError`.
- A rejected API key (HTTP 403) raises `AuthError` without the key in the
  message.
- `AuthorsClient.search()` accepts `fields=`, the same field-selection
  parameter `PapersClient.search()` takes.
- `SnippetOffset` model: `Snippet.snippetOffset` accepts both the
  published object form (`{"start", "end"}`) and the `[start, end]`
  array the captured payloads carry.

### Changed

- An API key that is blank after trimming counts as no key: the client
  sends no `x-api-key` header instead of an empty one.
- Search pages refuse a request whose `offset` plus page size reaches
  the API cap of 10,000 with `ConfigurationError`, instead of letting
  the API answer HTTP 400.
- `papers.batch()` and `authors.batch()` strip surrounding whitespace
  from ids and reject blank ones with `ConfigurationError`.
- `bulk_iterate()` raises `ConfigurationError` for a negative `limit`,
  sends no request for `limit=0`, and raises `APIError` when the API
  answers the same continuation token twice.
- Wrong-shaped HTTP 200 bodies raise `APIError` with the request and
  response attached: a batch POST that answers without an array, a
  recommendations answer without `recommendedPapers`, and a release
  list that is not a JSON array.
- `ValidationError`s raised while parsing records (including
  `search_match()` and `batch()`) now carry the HTTP `request` and
  `response`.

### Fixed

- `RecommendationsClient` no longer returns `[]` for a malformed answer
  body; it raises `APIError`.
- `CitationContext` accepts the singular `context` field next to
  `contexts`.
- `scholiast.__all__` lists `RecommendationsClient`,
  `RecommendationsSyncClient`, and `SEMANTICSCHOLAR_AUTHOR_DIALECT`.
