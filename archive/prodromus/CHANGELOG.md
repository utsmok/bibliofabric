# Changelog

All notable changes to prodromus are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `ProdromusClient` and the generated `ProdromusSyncClient` for the bioRxiv
  and medRxiv API (`https://api.biorxiv.org`), with no credentials required.
- `details`: `get()` (every version of a DOI), `search()` and `iterate()`
  over a date range with an optional subject category, and `recent()` for
  the newest posts by count or by days.
- `published`: `get()` by preprint or journal DOI, `search()` and
  `iterate()` over a date range, `by_publisher()` and
  `iterate_by_publisher()` for a publisher DOI prefix, and `biorxiv()` for
  the `pub` route.
- `funders`: `search()` and `iterate()` over the preprints that declare a
  funder ROR id.
- `statistics`: `content()` and `usage()` per month or year.
- Pydantic models `Preprint`, `FunderDeclaration`, `PublishedArticle`,
  `ContentStatistic`, and `UsageStatistic`; error statuses that the API
  answers with HTTP 200 raise `APIError` with the request and response
  attached.
- `published.recent()` for the cursorless `pub` recent forms (`/pub/{N}`
  and `/pub/{N}d`), and `published.iterate_biorxiv()` over the `pub` date
  route.
- The exports `STATISTICS_INTERVALS`, `check_status`, `message`,
  `date_range`, and `server_segment` at the package top level, and the
  documentation pages [Upstream quirks](../../docs/prodromus/upstream-quirks.md)
  and the API reference.

### Changed

- `details.recent()` returns a `Page[Preprint]` (one cursorless page)
  instead of a bare list, matching `published.recent()`.
- `date_range()` accepts `date` and `datetime` objects next to
  `YYYY-MM-DD` strings, rejects dates that do not exist such as
  `2026-02-31` (the API accepted them and answered an error status), and
  rejects strings it cannot parse instead of sending them upstream.
- Validation errors from malformed records carry the request and response;
  the statistics models map blank, `NA`, and `n/a` markers on the count
  and year fields to `None` before validation.

### Fixed

- `check_status()` recognizes `OK` in any capitalization, passes only the
  `no ... found` empty-answer family, and raises `APIError` (with the
  request and response attached) instead of `ConfigurationError` for real
  errors.
- `next_cursor()` no longer stops iteration when the API omits `total`
  (the recent and some list answers), and ignores a non-advancing or
  negative cursor and a non-positive count instead of looping forever or
  emitting a wrong cursor.
- DOIs with parentheses or other path-hostile characters are
  percent-escaped in `details.get()` and `published.get()` paths.
- Empty DOIs, empty ROR ids, and blank categories raise
  `ConfigurationError` before a request; the DOI prefix check for
  `by_publisher()` rejects strings like `10.15252/embj` and `0.15252`.
