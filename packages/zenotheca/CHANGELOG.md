# Changelog

All notable changes to zenotheca are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Package-root exports for `ZenothecaVocabulary` and the OAI-PMH answer
  models (`OaiRecord`, `OaiHeader`, `OaiRecords`, `OaiSet`, `OaiSets`,
  `OaiIdentifiers`, `OaiIdentifyResponse`, `OaiFormats`, `OaiError`,
  `OaiRequest`, `OaiResumptionToken`, `OaiIdentify`, and
  `OaiMetadataFormat`).
- Vocabularies resource (`VocabulariesClient`): `search()`, `iterate()`,
  and `get()` for the `/vocabularies/{name}` lists (`resourcetypes`,
  `licenses`, `languages`, `communitytypes`) and for the top-level
  `funders`, `awards`, `affiliations`, and `subjects` routes, with the
  `ZenothecaVocabulary` model.
- `records.communities()` for the communities of a record, and
  `records.export()` for the twelve export formats in
  `RECORD_EXPORT_FORMATS` (BibTeX, CSL, DataCite JSON and XML, DCAT-AP,
  CodeMeta, CFF, and others).
- OAI-PMH client (`OaiClient`) for `https://zenodo.org/oai2d`:
  `identify()`, `list_metadata_formats()`, `list_sets()`,
  `list_identifiers()`, `list_records()`, `get_record()`, plus
  `iterate_records()` and `iterate_identifiers()` over resumption tokens.
  OAI errors map to bibliofabric exceptions (`noRecordsMatch` answers an
  empty page, `idDoesNotExist` raises `NotFoundError`, bad arguments raise
  `ConfigurationError`).
- `ZenothecaCommunitiesClient.subcommunities()`.
- Optional access token: `ZENOTHECA_API_TOKEN` (hidden from `repr`)
  sends `Authorization: Bearer` and switches to the authenticated dialect
  with a page size cap of 100.
- Pydantic models for vocabulary entries and the OAI-PMH answers
  (`OaiIdentifyResponse`, `OaiFormats`, `OaiSets`, `OaiIdentifiers`,
  `OaiRecords`, `OaiRecordResponse`, `OaiRecord`, `OaiHeader`,
  `OaiResumptionToken`, and friends).
- Initial client for the Zenodo REST API: `ZenothecaClient` with the
  `records` resource (`get`, `exists`, `search`, `iterate`, `count`,
  `versions`, `latest`, `files`, `download_file`) and the `communities`
  resource (`search`, `get`, `iterate`, `records`).
- Generated sync twin: `ZenothecaSyncClient`, `ZenothecaRecordsSyncClient`,
  `ZenothecaCommunitiesSyncClient`.
- Pydantic models for records, record metadata, files, file listings,
  communities, and community metadata.
- Elasticsearch `q` clause builders (`term`, `phrase`, `community`,
  `resource_type`, `any_of`, `all_of`).
- `normalize_record_id()` and `normalize_community_slug()` for the bare id,
  DOI, and URL spellings Zenodo answers.
- The two search routes (the record search and the search over the records
  of one community) run in their own `search` rate class at 0.5 requests
  per second, because they allow 30 requests per minute without a token.
  The overall default is 2 requests per second for the other routes, which
  allow 133 per minute.

### Changed

- `records.collect()` and `records.first()` accept `all_versions` like
  `search()`, `iterate()`, and `count()`.
- `records.download_file()` streams through the bibliofabric atomic
  download helper: the body lands in a temporary file next to `dest` and
  replaces it only when complete, and the request sends
  `Accept: application/octet-stream` instead of the JSON `Accept`.
- `communities.records(on_error="skip")` logs a warning per skipped record
  and records the pydantic error in `failures`, like
  `ResourceClient.search()`; validation errors carry the HTTP context.
- Vocabulary entry validation raises `bibliofabric.ValidationError` with
  the request and response attached.
- Every `links` model field accepts arbitrary JSON values, not only URL
  strings.

### Fixed

- OAI-PMH continuation pages send only `verb` and `resumptionToken`;
  previously `metadataPrefix`, `from`, `until`, and `set` travelled
  alongside the token, which OAI-PMH 2.0 answers with `badArgument`.
- The OAI client reads only HTTP 422 answers as OAI-PMH bodies. Other
  error statuses (429, 5xx) raise their own bibliofabric exceptions, and a
  non-XML HTTP 200 body raises `APIError` instead of an `ElementTree`
  traceback.
- OAI metadata whose payload sits outside any XML namespace no longer
  reports the OAI schema URI as `metadata_namespace`.
- The OAI endpoint URL follows the client's `base_url` host; the
  `ZENODO_OAI_BASE_URL` constant stays as the documented default.
- `normalize_record_id()` accepts `https://doi.org/10.5281/zenodo.<id>`
  URLs, rejects DOI spellings whose suffix is not all digits
  (`10.5281/zenodo.bogus.123`), and reports trailing-slash URLs as
  `ConfigurationError` instead of raising `IndexError`.
- `normalize_community_slug()` reports a community URL without a slug as
  `ConfigurationError` instead of raising `IndexError`.
- Community slugs are URL-quoted in `communities.records()` and
  `communities.subcommunities()`.
- `vocabularies.search()` clamps `page_size` to 25 and rejects pages whose
  offset crosses the 10,000-entry window before sending.
  `vocabularies.iterate()` rejects a negative `limit` before any request
  and answers `limit=0` without one.
- Single-entity routes that answer a JSON body that is not an object raise
  `APIError` with the response attached instead of validating an
  all-`None` model.
