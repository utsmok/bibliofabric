# Changelog

All notable changes to this project are documented in this file. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- `SeriatimClient` and the generated `SeriatimSyncClient` for the ISSN Portal.
- `records` resource for the `/resource/ISSN/{issn}` JSON-LD route with
  `get`, `raw` and `exists`, plus `issn_l` for `/resource/ISSN-L/{issn}`.
- `search` resource that reads the Portal's HTML result page with typed
  hits, paging, `count`, and a page iterator.
- `ltwa` resource that reads the Title Word Abbreviation table with typed
  rows, paging, and an iterator over the whole table.
- `issn_l.download_table()` and the readers `iter_issn_to_issn_l()` and
  `iter_issn_l_clusters()` for the public ISSN-L table zip, which maps every
  assigned ISSN to its ISSN-L.
- Typed models for record nodes, search hits, and LTWA rows; every model
  keeps unknown keys and record models keep the raw JSON-LD node.
- ISSN validation and normalization helpers on top of `bibliofabric.ids`.

### Changed

- `records` and `issn_l` are `ResourceClient` subclasses for `get`, `raw`,
  and `exists`; the unusable inherited entry points (`search`, `iterate`,
  `collect`, `first`, `count`, `batch_get`) raise `ConfigurationError`
  naming the client and method before any HTTP call.
- `search.page()` and `ltwa.page()` validate options before a request:
  `page_size` must be 1 to 100 (the Portal form cap), `sort_field`,
  `sort_order`, and the LTWA `sort` and `order` must be Portal values,
  bare string filters (`iso_country`, `category`, `languages`, and the
  other multi-value keys) wrap into the criterion form, and sort flags
  alone are not a search criterion.
- `search.iterate()` and `ltwa.iterate()` follow the shared limit rules:
  `limit=0` yields nothing without a request, a negative limit raises
  `ConfigurationError`.
- `issn_l.download_table()` uses the shared atomic download (a temporary
  file next to the destination, moved into place at the end), sends
  `Accept: application/zip, */*`, and follows a client `base_url`
  override instead of always hitting `portal.issn.org`.

### Fixed

- `parse_issn_record()`, `parse_issn_l()`, and `record_issn()` raise
  `ValidationError` (with the request and response attached where known)
  instead of `ConfigurationError` for a node the models cannot read, and
  `parse_search_page()` attaches the request and response to its
  `APIError`.
- `SeriatimUnwrapper.item()` raises `ValidationError` when the node is
  not a JSON-LD object.
- Search rows keep every "Other Medium" link in one cell instead of
  dropping all but the last one.
- `TitleValue.main_title` and `IdentifiedBy.main_title` also accept the
  untagged string form the Portal sends, and identifier nodes whose
  `type` is a list validate.
- `is_valid_issn()` returns `False` for strings with non-ASCII digits
  (superscript or fullwidth) instead of raising `ValueError`.
- The ISSN-L table readers skip blank, whitespace-only, and one-column
  lines and read the byte order mark the files carry.
