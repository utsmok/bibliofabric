# Changelog

All notable changes to diurnalia are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `DiurnaliaClient` and the generated `DiurnaliaSyncClient` for the DOAJ API v4 (`https://doaj.org/api/v4`), with no credentials required.
- `journals` and `articles` resources. Each exposes `search()`, `iterate()`, `collect()`, `first()`, and `count()` with the `page`/`pageSize` dialect, `get()` through the search route (`JournalsClient.get(issn)` and `ArticlesClient.get(doi)`), and `get_by_id()` through the record routes (`/api/v4/journals/{id}` and `/api/v4/articles/{id}`).
- `issn_query()` and `doi_query()` helpers that build normalized fielded clauses.
- `journals.download_csv()` and `iter_journal_csv()` for the public CSV export of every DOAJ journal (`https://doaj.org/csv`).
- Pydantic models for journal and article records and every `bibjson` field the API serves (`Journal`, `Article`, and their parts), all open to extra fields.
- `DiurnaliaSettings` with the `DIURNALIA_` prefix; the request pace defaults to 1 per second against the documented limit of 2 per second.

### Changed

- `journals.download_csv()` streams through `BaseApiClient.download()`: it sends `Accept: text/csv, */*`, creates parent directories, and writes a temporary file that replaces the destination only after the last chunk, so an interrupted download leaves no partial file.
- `issn_query()` and `doi_query()` normalize through `bibliofabric.ids`, accept ISSN URLs (for example `https://portal.issn.org/resource/ISSN/1932-6203`) and DOI URLs, and reject values without the identifier shape with `ConfigurationError`. `doi_query()` quotes Lucene special characters, so a SICI DOI with colons and parentheses searches instead of answering 400.
- `iter_journal_csv()` pads rows shorter than the header with empty strings and drops cells past the header, so no key or value is `None`.
- `Article.issns` falls back to the `bibjson.identifier` entries of type `pissn`, `eissn`, or `issn` when `bibjson.journal.issns` is empty, which the article search omits; the record order is kept and duplicates are dropped.

### Fixed

- `journals.get()` and `articles.get()` raise `ConfigurationError` on `select=` instead of silently ignoring the argument; DOAJ has no field selection.
- A query of only whitespace raises `ConfigurationError` before a request, and `get_by_id()` strips and rejects blank ids the same way.
- A page whose window passes record 1000 raises `ConfigurationError` before a request, also for page sizes that do not divide 1000 (page 143 at `pageSize=7` starts at record 994).
- `batch_get()` is disabled (`batch_size = 0`): DOAJ has no multi-record route, and the inherited method silently ran an unfiltered match-all search.
- `get_by_id()` raises `ValidationError` when the record route answers a body that is not a JSON object, instead of a bare pydantic error.
