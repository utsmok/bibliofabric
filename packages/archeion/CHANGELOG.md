# Changelog

All notable changes to archeion are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `ArcheionClient` and the generated `ArcheionSyncClient` for the arXiv API
  (`https://export.arxiv.org/api`), with no credentials required and the
  pace of the arXiv terms of use (one request every three seconds, one
  connection).
- `client.query` for `/api/query`: `search()` with `search_query`,
  `id_list`, `sortBy`, `sortOrder`, `start`, and `max_results`;
  `iterate()` up to the documented reach of 30,000 results; `get()` and
  `batch_get()` by arXiv id; and `count()`.
- The query helpers `clause()`, `date_range()`, and `combine()`, which
  build `search_query` values with field prefixes, phrase quoting, and
  12-digit GMT date ranges.
- The `BATCH_SIZE` constant (100 ids per `id_list` request), and
  `on_error` and `failures` parameters on `batch_get()`, matching
  `search()` and `iterate()`.
- `parse_feed()`, which turns the Atom feed into plain dicts.
- Pydantic models `ArxivEntry`, `ArxivAuthor`, and `ArxivLink`, with the
  properties `arxiv_id`, `versioned_id`, `version`, `pdf_url`, and
  `author_names`.

### Fixed

- `batch_get()` no longer lets an unversioned id overwrite the newest
  version with an older one: of the entries a feed lists for one paper, it
  keeps the highest version (first on ties). Requesting
  `1706.03762v1,1706.03762` returns v1 for the versioned id and v7 for the
  base id.
- A malformed query or id now reaches the caller as
  `ConfigurationError` ("arXiv rejected the query: ...") even though arXiv
  answers it with HTTP 400: `QueryClient` parses the Atom error feed
  inside the 400 body, matches error entry ids with both the `http://` and
  `https://` prefix, and attaches the response. Other upstream bodies are
  `APIError`: a body that is not XML, a root element that is not an Atom
  `feed` (an HTML maintenance page), or a 400 body that is no error feed.
- `iterate()` no longer skips records after a partial page and no longer
  sends a wasted trailing request when `totalResults` is missing: it
  advances `start` by the number of records the feed answered and stops at
  the first short or empty page. `limit=0` yields nothing without a
  request (a negative limit still raises), and `page_size` is checked
  against the 2000 cap even when `limit` is smaller.
- Blank ids (`""`, `"   "`, `"arXiv:"`) are dropped from `id_list` and
  `batch_get()`; ids that all normalize to nothing raise
  `ConfigurationError`. `search()` takes at most `BATCH_SIZE` (100) ids
  per call and points at `batch_get()` and `iterate()` for longer lists.
- `on_error` is validated before any request, so a bogus policy raises
  `ConfigurationError` even when a page answers no entries, instead of
  being silently ignored.
- `ValidationError` carries the HTTP request and response of the query
  that produced the entry, including when the response is detached.
