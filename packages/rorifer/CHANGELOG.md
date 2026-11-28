# Changelog

All notable changes to rorifer are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial client for the ROR API v2: `RoriferClient` with the
  `organizations` resource (`get`, `exists`, `search`, `iterate`, `collect`,
  `first`, `count`, `match_affiliation`, `find_by_external_id`,
  `find_by_funder_doi`) and the `dumps` helper for the Zenodo data dumps
  (`list`, `latest`, `download`).
- `RoriferClient.heartbeat()` for the health check of the API.
- Generated sync twin: `RoriferSyncClient`, `OrganizationsSyncClient`,
  `DumpsSyncClient`.
- Pydantic models for organizations, affiliation matches, and dumps.
- `iter_dump_records()` and `index_external_ids()` to read a downloaded dump
  without loading it whole.
- `fundref_id_from_doi()` and `fundref_doi_from_id()` for the Crossref Funder
  Registry crosswalk.
- A default pace of 6 requests per second (ROR does not enforce its client
  id rate limit tiers at the moment). Requests to Zenodo run in their own
  rate class at 0.5 requests per second, because the anonymous Zenodo search
  accepts 30 requests per minute.
- `dumps.list()` lists every ROR release, one record per release, across
  pages of 25 records. `dumps.latest()` reads the Zenodo concept record,
  which redirects to the newest release.
- `search()`, `iterate()`, `collect()`, and `first()` raise
  `ConfigurationError` for `page_size=`, because ROR fixes pages at 20
  records. `iterate()` raises `ConfigurationError` when a query needs page
  501.
- `get()` and `exists()` accept ids in the forms `<id>`, `ror.org/<id>`, and
  `https://ror.org/<id>`.
- A response body that is not a JSON object, or that has no `items` list,
  raises `APIError`. A record whose fields do not fit the model raises
  `ValidationError`.

### Changed

- `dumps.download()` writes the zip to a temporary file next to the
  destination and moves it into place when the last chunk arrived, so an
  interrupted download leaves no partial file behind.

### Fixed

- `dumps.list()` keeps the Zenodo page size of 25 records on every page; a
  `limit` above 25 no longer fetches the wrong offset on the final page.
- `iter_dump_records()` raises `ConfigurationError` when the JSON member of
  a dump zip ends before the closing `]`, when a record lacks the comma
  before the next one, and for a stray `[` between records. A zip that
  holds several JSON members now reads the `*_schema_v2.json` member, as
  the ROR v1 zips do.
- `compact_external_id()` strips hyphens as well as whitespace, so a
  hyphenated ISNI (`0000-0004-0399-8953`) matches in
  `find_by_external_id()` and in the dump index.
- An `errors` string in a ROR answer is reported as one message instead of
  one character at a time.
