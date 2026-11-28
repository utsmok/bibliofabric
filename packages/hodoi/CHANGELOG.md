# Changelog

All notable changes to hodoi are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial client for the DOI System proxy at doi.org: `HodoiClient` with
  `agencies()` (registration agency lookup, in requests of at most 100
  DOIs), `handle()` (typed Handle.net records), `landing_url()`,
  `content()` (negotiated metadata with typed JSON models), and `raw()`
  (un-parsed bytes).
- `resolve()`, which returns the proxy's 302 answer to
  `GET https://doi.org/{doi}` with the landing page URL in the `Location`
  header.
- `locations()`, which reads the proxy's `?action=showurls` listing into
  `RedirectLocation` models, and `parse_locations()` for the XML.
- The `cert` filter of `handle()`, and lists for its `index` and `type`
  filters, sent as repeated query parameters.
- `doi_path()` (percent-encoding for the URL path), `ra_chunks()`, and
  `RA_MAX_PATH_CHARS`.
- Media type catalog in `hodoi.media_types` with the Crossref, DataCite,
  and mEDRA support matrix.
- Pydantic models for the `/ra/` answers, Handle records, and the CSL JSON,
  DataCite JSON, and schema.org JSON-LD representations.
- Generated sync twin: `HodoiSyncClient`.
- DOIs are percent-encoded before they enter the URL path. A DOI inside a
  URL form is decoded first, and its query string or fragment is cut, as in
  `https://doi.org/10.1038/nature12373?from=mail`.
- `/ra/` lookups split long DOI lists so that no request path passes 4000
  characters.
- Every entry of a `/ra/` answer is validated. A body that is not a list
  raises `APIError` with the request and response attached, and a
  malformed entry raises `ValidationError`.
- `content()` returns `None` for an HTTP 204 answer and accepts a media
  type with parameters, such as `application/vnd.citationstyles.csl+json;
  charset=utf-8`.
- `AGENCY_SUPPORT` matches the live answers of 2026-11-28: RIS for mEDRA,
  and no RDF XML or Turtle for DataCite.

### Changed

- `parse_locations()` takes the `httpx.Response` instead of the body text,
  so its errors carry the request and response.
- `content()` compares the answered `Content-Type` with the requested
  media type (parameters excluded) and raises `APIError` on a mismatch, so
  a DOI without a metadata server no longer returns publisher HTML as
  metadata.
- `resolve()` forces `follow_redirects=False`, so it returns the resolver's
  302 even when `HODOI_FOLLOW_REDIRECTS=true`.
- `handle()` raises `ConfigurationError` for a boolean filter value such as
  `index=True`, which the old code sent as the string `"True"`.
- Upstream problems raise `APIError` or `ValidationError` with the request
  and response attached instead of `ConfigurationError`: a `/ra/` body
  that is not a list, a `/ra/` answer with no entry, a handle record
  without a `URL` value, and a showurls body that is not the listing.

### Fixed

- `ra_chunks()` counts the `/ra/` prefix in the 4000-character budget, so a
  chunked request path stays within `RA_MAX_PATH_CHARS`.
- `strip_doi_form()` strips whitespace after removing the wrapper, so
  `doi: 10.1038/nature12373` normalizes.
- `handle()` raises `APIError` when an HTTP 200 body carries a
  `responseCode` other than 1 (success) or 200 (values not found).
- `HandleValueData.value` accepts the `HS_SITE` JSON object and the
  `HS_VLIST` list of entries.
- `SchemaOrgThing` accepts the JSON-LD collection forms of `@context` (an
  object or list) and `@type` (a list).
- `DataciteRecord.publisher` and its `titles` entries accept values of any
  JSON type; the old `dict[str, str]` fields rejected non-string values.
- The unwrapper's `item()` raises `ValidationError` for a body that is not
  a JSON object instead of returning an empty mapping, and its readers
  raise `APIError` for an `errors` envelope instead of
  `ConfigurationError`.
- Every `validate_model()` call attaches the request and response, so a
  `ValidationError` names the HTTP call that produced the payload.
- Tests build settings with every field explicit and clear every `HODOI_`
  variable, so the suite ignores credentials exported in the shell.
