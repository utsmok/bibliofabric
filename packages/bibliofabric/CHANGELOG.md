# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.29.0] - 2027-01-02

### Added

- `WikidataClient.entities.iterate_ids()` takes `concurrency=` and runs its
  chunks in windows of that size. With `on_error="skip"`, a chunk that holds
  a second unknown id is split in halves, which takes fewer requests than one
  retry per unknown id.
- `PubmedClient(mailto=...)`. The `email` parameter falls back to `mailto`
  when `email` is unset or blank.
- `bibliofabric-monitor`: `DATAVERSE_BASE_URL` picks the Dataverse host, and
  the raw probes send `DATAVERSE_API_KEY`.

### Changed

- PubMed paces at 10 requests per second when `api_key` is set and
  `max_requests_per_second` is not. The pace was 3.
- re3data `search()`, `iterate()`, `collect()`, and `first()` return the full
  catalog when called without a filter, because the route now answers such a
  request. They raised `ConfigurationError` before.
- Open Library accepts a `page_size` of at most 1,000, the documented
  maximum. The client allowed 10,000, which the server answers with an error.

### Fixed

- A same-origin redirect keeps a credential that travels as a query
  parameter, such as the OpenAlex `api_key`.
- A 401 from another host at the end of a redirect no longer discards the
  cached access token.
- `bibliofabric-monitor`: the probes for HKDir, ClinicalTrials, OpenAlex,
  lobid-gnd, arXiv, re3data, and DataCite match what those APIs answer now.

## [0.28.0] - 2026-12-31

### Added

- `bibliofabric.concurrency.run_chunks` runs one coroutine per chunk with a
  bound and returns the results in input order.
- The bulk methods of PubMed, PubTator, OpenCitations, ORCID, Wikidata,
  Software Heritage, and the DOI agencies lookup accept `concurrency=`.
- `BaseApiClient.download` takes `checksum`, `checksum_algorithm`, and
  `checksum_error_message` and verifies the digest in the same worker
  calls as the chunk writes, before the downloaded file replaces its
  target. A mismatch removes the temporary file and leaves an existing
  target untouched.
- `BaseApiClient.request` accepts a `Path` or an `httpx.AsyncByteStream`
  as `content` and streams it in 64 KiB chunks; retries and 401 token
  refreshes replay a `Path` upload from byte zero.
- `bibliofabric.concurrency` exports `run_in_thread`.
- `bibliofabric-monitor`: specs for the 15 clients without one, so all 65
  clients have a spec, including the OAI-PMH feeds of DOAB and OAPEN and
  the credential-gated `base` and `wanfang`. A test fails by name when a
  client ships without a spec.

### Changed

- Bulk methods send their chunks up to `max_concurrency` at a time instead
  of one after another. PubTator asks callers to serialize, so its bulk
  export still sends one chunk at a time by default.
- Async clients call `SqliteCache` and custom caches on a worker thread, so
  a slow disk or a locked database no longer blocks the event loop. A custom
  `ResponseCache` must be thread-safe.
- `bibliofabric.openaire` sends one Graph request at a time by default
  (`max_concurrency` 1, was 4), as OpenAIRE asks.
- `bibliofabric.datacite` paces at 3 requests per second, up from 1.5, when
  `mailto` is set and reaches the `User-Agent`.
- Export keys that collide no longer rescan every earlier suffix. 3,000
  colliding records take 10 ms, down from 2 s.
- Bounded `iterate()` and `collect()` calls without an explicit `page_size`
  fetch `limit`-sized pages instead of full harvest pages: `collect(limit=10)`
  on OpenAlex reads about 15 KB instead of about 150 KB. With
  `on_error="skip"`, skipped records are topped up from the next page, so a
  walk can issue extra requests; it still ends only at `limit` or the end of
  the stream.
- PMC open-data files, ScienceDataBank dataset files, and DSpace
  bitstreams verify their declared checksum during the download, without
  reading the file back. DSpace raises a missing or unknown declared
  checksum before sending the download request; before, the download
  happened first.
- Zenodo `upload_file` streams `Path` uploads in 64 KiB chunks instead of
  reading the file into memory. A 307/308 redirect replays the full file.
- ClinicalTrials `download_csv` writes each page to the temporary file off
  the event loop instead of holding `response.text` in memory. A failing
  page leaves the target untouched. Page fetches still go through
  `request()`, so they keep the retry policy.
- ClinicalTrials `search()`, `iterate()`, `collect()`, and `download_csv()`
  send `filter.ids` when every `query.*` parameter holds only NCT IDs and
  other filters are present, because the API ignores filters next to such
  a query. An existing `filter.ids` is intersected; a disjoint intersection
  raises `ConfigurationError`.
- NSF Awards `batch_get()` sends up to 25 ids per request as a comma-joined
  `id` parameter, the documented page cap, instead of raising.
- `bibliofabric.jats.parse_jats` walks the document once instead of nine times.
  Three real full texts parse about 1.5 times faster, with the same result.
- Fifteen paginated dialects declare an `iterate_page_size` near the
  upstream maximum (Europe PMC and lobid 1000; Dataverse, HAL, and Open
  Library 500; CORE, DOAB, and OAPEN 100; smaller sizes for NSSD, OpenStax,
  Wanfang, and Yiigle), so `iterate()` and `collect()` send 2 to 50 times
  fewer requests. `search()` keeps its default page size.

### Deprecated

- `bibliofabric.datacite` GraphQL: `query()` emits a `DeprecationWarning`.
  DataCite retires the API in July 2027.

### Fixed

- A bot challenge sent with HTTP 403 or 405 raises `BlockedError` instead of
  `AuthError` or `APIError`.
- Wikidata overload errors that arrive with HTTP 200 (`maxlag`, `readonly`,
  `cirrussearch-too-busy-error`, `ratelimited`) are retried and then raise
  `RateLimitError`.
- Internet Archive Scholar rate-limit and outage pages that arrive with
  HTTP 200 are retried and then raise `RateLimitError` or `APIError`.
  `health()` returns `False` for such a page.
- PubTator `export.get()` raises `NotFoundError` only for HTTP 400. An outage
  or a rate limit keeps its own error.
- Open Policy Finder `get()` raises `NotFoundError` when the API answers
  with no record, instead of `ValidationError`.
- `PublisherSummary.imprints_id` accepts the list the API sends. Before, most
  publication records failed validation.
- Sync bulk calls respect `disable_retries()` in their worker threads.
- `BaseApiClient` attaches its credential only to requests for the
  `base_url` origin and the origins in the new `auth_origins` setting
  (OpenAlex: `content.openalex.org`; Pangaea: `download.pangaea.de`).
  Before, `CrossrefClient.retraction_watch.iter_rows()` sent the Crossref
  key to gitlab.com. A 401 from another origin no longer clears a cached
  token.
- Software Heritage, DSpace, and NSF Awards keep a caller-supplied id
  inside one percent-encoded path segment, and an empty id or a dot segment
  raises `ConfigurationError`. Before, an id with `/`, `?`, or `#` could
  change the route or add a query parameter.
- `bibliofabric-monitor`: 23 specs match what the clients return and the
  APIs answer today. Twelve stale upstream defects are cleared, six probes
  carry the count they need to classify a silent answer, and five probes
  send the request shape the APIs accept now.

## [0.27.0] - 2026-12-30

### Added

- `llms.txt` at the root of the docs site
  (`https://utsmok.github.io/bibliofabric/llms.txt`), in the format that
  <https://llmstxt.org> defines. MkDocs builds it on every build from
  `mkdocs.yml` and `docs/index.md`: the guide pages, the core pages, one
  entry per client with its import path and key, and the roadmap and monitor
  pages.
- `python -m bibliofabric.doctor` reports which credentials every client
  has and, with `--live`, whether each client reaches its API with one
  small request. The status values and the exit code are on the "Doctor"
  page.
- `bibliofabric.pmc`: the PubMed Central ID Converter (200 ids a request)
  and the per-record routes of the Open Access Subset Open Data bucket:
  versions, objects, manifests, and downloads with an md5 check.
- `bibliofabric.mendeleydata`: Mendeley Data datasets by id or DOI, their
  versions, files, folders, snapshots, and metrics, and the OAI-PMH list
  route.
- `bibliofabric.internetarchivescholar`: the fatcat catalog of Internet
  Archive Scholar (releases, works, containers, creators, and files by DOI,
  PMID, or id) and the Wayback Machine capture of a paper.
- `bibliofabric.pangaea`: the DOI landing of a PANGAEA data set with its
  citations and downloads, the search index behind the PANGAEA search
  engine, and the OAI-PMH provider.
- `bibliofabric.sciencedatabank`: Science Data Bank (scidb.cn) data sets
  by DOI, resolved through DataCite, with the file tree of a version
  (md5 and size) and downloads with an md5 check.
- `bibliofabric.dspace`: the DSpace 7 client for one installation, named
  by `DSPACE_BASE_URL`: the item behind a handle, DOI, or UUID, the
  bitstreams of its ORIGINAL bundle, and streamed downloads with an
  optional checksum check. The parsing that the DOAB and OAPEN clients
  share moved to `bibliofabric.dspace.parsing` and keeps its old import
  path.
- `osfpreprints`: `client.projects` reads a project (an OSF node) through
  its GUID, with `files()` walking the `osfstorage` folders of the project
  and its components, and `osf_guid()` reads the GUID out of an OSF DOI
  or URL.
- `bibliofabric.jats`, a typed reader for JATS documents, and
  `EuropePmcClient.articles.full_text()`, which returns the article with
  its authors, affiliations (with ROR ids), references, funding, and
  keywords.
- `openalex`: `WorksResource.paid_pdf_availability()` and
  `WorksResource.buy_content_pdf()` for the paid content PDFs, with the
  `PaidPdfAvailability` model.
- `crossref`: `Work.tdm_links`, `Work.elsevier_pii`, and
  `Work.preprint_dois`.
- `datacite`: `DoisResource.by_related_identifier()` returns the DOIs
  whose related identifiers name a DOI.
- `core`: `WithheldError` (a `NotFoundError`) for a record the source
  withholds from this client, and `BlockedError` (an `APIError`) for a bot
  challenge page or an empty 202.
- `core`: `CoreClient.last_rate_limit_headers` holds the `x-ratelimit-*`
  headers of the last CORE answer.
- `figshare`: a DOI whose last segment is a UUID names the item by that
  UUID, as on 4TU.ResearchData, and `FigshareArticle` and
  `FigshareCollection` keep `uuid`. The new page "Figshare-hosted
  repositories" shows the client against `https://data.4tu.nl/v2/`.

### Changed

- `BaseApiSettings.shared_pacing` now also spaces the clients of different
  sources that share a host and a credential, at the slowest
  `max_requests_per_second` any of them declares. Europe PMC and OLS on
  `www.ebi.ac.uk` no longer send twice what the host allows, and the ROR
  client and the Zenodo client no longer do so on `zenodo.org`.
- `figshare`: `articles.get()` resolves a DOI that names no id through
  `GET /articles?doi=<doi>`, which every Figshare installation answers and
  which matches the DOI exactly.
- `europepmc`: `articles.supplementary_files()` sends
  `includeInlineImage=no` and waits at least 180 seconds for the first
  byte. Without the parameter the route answered HTTP 500 on 2026-12-28
  and 2026-12-29. A response that withholds the file raises
  `WithheldError`.
- `openalex`: `WorksResource.oa_pdf_urls()` returns the copies best first,
  with open-access locations before the rest.
- `semanticscholar`: a paper batch whose fields include
  `embedding.specter_v2` asks at most 400 ids a call, a size error splits
  the chunk and asks again, and the 400 `no valid paper ids given` returns
  no records for those ids. An author `select` that names the removed
  field `aliases` raises `ConfigurationError` before any request.
- `BaseApiClient.download()` raises `NetworkError` when fewer bytes than
  the announced `Content-Length` arrive, so a cut download never lands as
  a complete file.
- A 429 without a `Retry-After` header holds the other requests of the
  same rate class for the delay that the retry waits.
- CORE: a response with `x-ratelimit-remaining` at 0 holds the next
  request until the reset time, and a 429 raises `RateLimitError` at once
  because the refused request already counted.

### Fixed

- `figshare`: `files()` and `version_files()` return the whole listing.
  They stopped at the first 10 entries.
- `rxiv`: `details.by_doi()` and `published.by_doi()` ask medRxiv when
  bioRxiv answers nothing, because both servers share the `10.1101`
  prefix and the wrong server answers an empty collection.
- `references.parse_citation()` keeps "et al." with the authors, splits
  the title from the author block when the title starts with a one-letter
  word, and reads glued initials such as `J.P.`.
- `jct` and `oaforward`: `inspect.signature()` and `typing.get_type_hints()`
  read `agreements.list()` again on Python 3.14; both raised `TypeError`
  because the annotation named the method instead of the builtin.
- Contract monitor report: the deployed report keeps the APIs that need a
  credential (BASE, CORE, NASA ADS, Open Policy Finder). The docs deploy
  builds the report without secrets and dropped their pages and table rows
  since 2026-12-23, which failed the strict docs build every night.
- Contract monitor: the bad-filter probe reads a count above the unfiltered
  baseline as inconclusive. A filter can only narrow, and on 2026-12-30
  DataCite reported 145 million DOIs in one answer and 92 million a minute
  earlier, which read as an honored filter and failed the release gate
  against the next run.

## [0.26.1] - 2026-12-20

### Fixed

- re3data: a `Repository` whose `endDate` wraps the date in a child element,
  such as `<r3d:offline>2024-02-29</r3d:offline>`, validates and reads the
  child's date. `r3d100011249` failed before.

## [0.26.0] - 2026-12-20

### Added

- `bibliofabric.zenodo`: `depositions.delete_file(deposition_id, file_id)`
  deletes one file from a draft. A new version draft starts with the files
  of the previous version, so a monthly upload uses it to drop the files
  the new version no longer has.

## [0.25.1] - 2026-12-20

### Added

- Documented the features released in 0.23.0 to 0.25.0 that the docs did
  not cover yet: OpenAlex OQL and OQO queries and translation, the
  `has_content.pdf` filter, the rate-limit budget helpers, Zenodo
  depositions and OAuth2 `client_credentials`, the JCT `/calculate` route,
  typed DOAJ CSV rows, the DBLP `DBLP_APP` identifier, the ROR `Client-Id`
  header, and the OpenCitations access token. The runnable examples ran
  against the live APIs on 2026-12-20.

### Fixed

- `bibliofabric.thoth`: a missing record now raises `NotFoundError`. The
  live API answers the GraphQL error `No record was found` for an unknown
  DOI or UUID; `_gql` maps it to `NotFoundError` instead of raising
  `APIError`, so a missing Thoth record is always a `NotFoundError`.

### Changed

- Contract monitor report: the overview opens with a list of the findings
  that need action, followed by one table of results for each API sorted
  by name. A glossary defines every label. The data links point at pinned
  commits on GitHub, so they no longer return 404.
- Contract monitor report: a defect known to come and go now reports
  "Flips between runs" with its reproduction rate, instead of a new
  contract break. Probes that stay inconclusive for 4 runs in a row
  appear as one finding with a likely cause for each API.
- The OpenAlex subwork probe and its upstream-quirks entry follow the
  7 December 2026 rename of `parent_works.link_type:subwork`.

## [0.25.0] - 2026-12-20

### Added

- `bibliofabric.oaforward`: added client for the public OA Forward Registry
  of Open Publishing Agreements CSV (`OaForwardClient` /
  `OaForwardSyncClient`, `OaForwardAgreement`, `OaForwardRegistry`,
  `iter_registry_rows`). The client does not cover the OA Switchboard
  registry. (BF-13)
- `bibliofabric.thoth`: added GraphQL client for Thoth Open Metadata
  (`ThothClient` / `ThothSyncClient`, `works`, `books`, `publishers`, and
  raw `graphql()`), with typed models for works, imprints, publishers,
  publications, and contributions. (OSNL-10)
- `bibliofabric.openalex`: added `query_oql()`, `query_oqo()`,
  `translate_oql()`, and `translate_oqo()` methods on `OpenAlexClient`
  (plus sync twins) and typed `has_content_pdf` (`has_content.pdf`) and
  `has_content_grobid_xml` (`has_content.grobid_xml`) filters on
  `WorksFilters`. (BF-23)

## [0.24.0] - 2026-12-20

### Added

- `bibliofabric.zenodo`: added `DepositionsResource` (`client.depositions`)
  supporting `list`, `get`, `create`, `update`, `delete`, `upload_file`
  (bucket PUT), `new_version`, `edit`, `discard`, and `publish`, plus
  `ZenodoDeposition` and `ZenodoDepositionFile` models. Added OAuth2
  `client_credentials` authentication (`ZENODO_OAUTH_CLIENT_ID`,
  `ZENODO_OAUTH_CLIENT_SECRET`, `ZENODO_OAUTH_SCOPE`, defaulting to
  `deposit:write deposit:actions`). (BF-22)
- `bibliofabric.jct`: added `JctClient.calculate(issn=..., funder=..., ror=...)`
  (and `JctSyncClient.calculate`) querying `GET /calculate`, plus
  `JctCalculation`, `JctCalculateRequest`, `JctRouteResult`, and
  `JctLogEntry` models (`extra="allow"`). (BF-26)
- `bibliofabric.opencitations`: added optional `access_token: SecretStr | None`
  (`OPENCITATIONS_ACCESS_TOKEN`) to `OpenCitationsSettings` and
  `OpenCitationsClient(access_token=...)`, sent in the redacted
  `authorization` header. (BF-27)
- `bibliofabric-monitor`: added specs for `core`, `nasads`, and
  `openpolicyfinder` (keeping `base` excluded). Forwarded credentials from
  `context.credentials` in existing specs for `pubmed`, `openaire`,
  `dataverse`, `dryad`, `figshare`, `osfpreprints`, `zenodo`, and
  `opencitations`. (BF-25, BF-27)

### Changed

- `bibliofabric.dblp`: migrated default base URL from `https://dblp.org` to
  `https://api.dblp.org/v1/` and added `app=` identification defaulting to
  `bibliofabric_<version>` (overridable via `DBLP_APP` or `app=`; pass
  `""` to omit). Removed `DBLP_COOKIE` from `bibliofabric-monitor`
  `REQUIRED_CREDENTIALS` and updated `specs/dblp.py`. (BF-24)
- `bibliofabric-monitor`: removed the `schedule:` trigger from
  `.github/workflows/monitor.yml` and extended `scripts/monitor_gate.sh` for
  local nightly runs in a clean worktree of `origin/main` with fail-closed
  secret guard, `origin/monitor-data` push, `docs.yml` dispatch, and a
  pinned sanitized regression alert issue. (BF-21)

### Fixed

- `bibliofabric.core`: `Work.data_providers` and `Output.data_provider` now
  accept `dict[str, Any]` entries alongside strings to match live CORE v3
  responses. (BF-25)
- `bibliofabric.openpolicyfinder`: added default `format=Json` query
  parameter on `/retrieve` resources (fixing HTTP 400 responses on live
  API calls), and updated `PublisherSummary.name`,
  `PublisherPolicySummary.permitted_oa`, and `PublicationSummary.issns` to
  accept the nested list/dict shapes returned by the live API. (BF-25)

### Removed

- `bibliofabric.ukrigtr`: deleted the retired GTR-2 resource modules
  (`configs`, `funds`, `organisations`, `outcomes`, `persons`, `projects`,
  `resources`), GTR-2 unwrapper/models, and their generated `_sync/` twins,
  leaving `client.v3` as the sole UKRI surface (`UKRIGTR_API_BASE_URL` now
  defaults to `https://gtr.ukri.org/api/v3`). (BF-19)

## [0.23.0] - 2026-12-19

### Added

- `RorSettings.client_id` (`ROR_CLIENT_ID`) and `RorClient(client_id=...)`
  send a redacted `Client-Id` header to the ROR API host only (never to
  Zenodo dump requests); passing `client_id=""` overrides the environment.
- `doaj.JournalCsvRow` and `doaj.iter_journal_csv_rows(path)` parse DOAJ
  journal CSV rows into typed Pydantic models including
  `subscribe_to_open`, `mirror_journal`, `open_journals_collective`, and
  `last_full_review_date` while keeping `iter_journal_csv` unchanged.
- Added `total_remaining_usd`, `total_credits_remaining`,
  `remaining_calls(endpoint="list")`, `can_afford(calls, endpoint="list")`,
  and `summary()` to `RateLimitInfo` and `RateLimitStatus`.
  `RateLimitInfo` and `PerSecondLimits` are now exported from
  `bibliofabric.openalex`.
- `BaseApiSettings.max_retry_timeout` caps total elapsed retry time
  (including `Retry-After` waits and limiter cooldowns), and
  `disable_retries()` (exported from `bibliofabric`) disables retries
  inside a context via a `ContextVar`.
- Added `tests/openstax/test_sync_in_event_loop.py` matching the sibling
  client suites.

### Changed

- HTTP cache (`CacheEntry`, `MemoryCache`, `SqliteCache`, and client
  cache handling) now implements RFC 9111 `Vary` matching (`Vary: *` and
  sensitive headers are never cached; `Accept-Encoding` is ignored) and
  freshness rules (`no-cache`, `max-age`, `Expires`, and
  `0.1 * (Date - Last-Modified)` heuristic freshness capped by
  `cache_ttl`). `SqliteCache` migrates legacy 9-column databases by
  adding the `vary` column on open. `docs/bibliofabric/caching.md` lists
  both implemented and unimplemented RFC 9111 directives.
- `export.to_wos` now writes standard `VR 1.0` headers, groups all `AU`
  lines (initials) before all `AF` lines (full names), and flattens
  embedded newlines in single-line fields (`TI`, `SO`, `DE`, `ID`, `AB`,
  `C1`, `CR`).
- `bibliofabric-monitor` (workspace member) now passes `credentials` into
  `discover()` so credentialed APIs run when secrets are configured,
  caches failed baselines per run, enforces `max_requests_per_api` in
  `RecordingClient`, preserves unencoded brackets in `redact_url`, and
  reads `SEMANTICSCHOLAR_API_KEY` when set. `dblp` requires
  `DBLP_COOKIE`.

### Fixed

- `to_ris` and `venue_to_ris` wrote values verbatim, so a title or
  abstract containing a newline broke the one-tag-per-line layout. Both
  RIS writers now flatten line separators in free-text values to single
  spaces through one shared helper.
- `export._util.dedupe_key` and `export.bibliometrix` now use bijective
  base-26 suffixes (`a`..`z`, `aa`, `ab`, ...) instead of overflowing
  past `z` into punctuation.

## [0.22.1] - 2026-12-19

### Fixed

- `venue_to_ris` wrote the full journal name under `JFULL`, which is not a
  RIS tag. RIS tags have two characters; the record now uses `JF`.

## [0.22.0] - 2026-12-19

### Changed

- The UKRI Gateway to Research GTR-2 API was retired by UKRI in December
  2026: every request to `https://gtr.ukri.org/gtr/api/` answers HTTP 410.
  `UkriGtrClient` now maps every 410 from a GTR-2 route to the new
  `RetiredApiError` (exported from `bibliofabric`), whose message says the
  API is retired and names `client.v3` (the GTR-3 API) as the replacement;
  a v3 request keeps the status it answered. The GTR-2 resources remain on
  the client; removal is a separate decision.
- Documented the retirement in the ukrigtr docs, updated the GTR-3 quirk
  notes from a 2026-12-18 live check (unknown query parameters are ignored
  and answer the unfiltered list, an unknown facet value silently answers
  an empty list, a page just past the capped `totalPages` answers a full
  window of records again, `idtype=grantRef` award lookups are
  case-sensitive), and switched the quick starts on the ukrigtr page to
  `client.v3`.

## [0.21.0] - 2026-12-18

### Added

- `DoiClient.citation(doi, format="apa")` returns a formatted citation
  through doi.org content negotiation. `format` takes `"bibtex"`, `"ris"`,
  `"csl-json"` (the parsed `CslItem`), or any CSL style name such as
  `"apa"` or `"harvard-cite-them-right"`. `DoiClient.citations(dois)`
  fetches many in request order with bounded concurrency. An unknown
  style name raises `APIError` with the 406 answer.
- Moved the `bibliofabric-monitor` API conformance monitor into the
  workspace (`c6a1ef86`) and added the nightly monitor workflow and
  release gate (`ecef7356`). (Note added retroactively in 2026-12.)

## [0.20.0] - 2026-12-18

### Added

- Venue export writers: `venue_to_bibtex` writes `@periodical` entries and
  `venue_to_ris` writes `TY  - JOUR` records from `ExportVenue`. The
  OpenAlex `Source` and Crossref `Journal` models convert through the new
  `as_venue` dispatch, and `venue_issns` lists the ISSN-L first.
- `group_retractions_by_doi` groups Retraction Watch records by the
  original paper's DOI, in file order; rows without a DOI land under
  `None`.
- `WikidataClient(sparql_base_url=...)` sends SPARQL queries to another
  host. Pass `SPARQL_SCHOLARLY_BASE_URL` from `bibliofabric.wikidata.dialect`
  to reach `query-scholarly.wikidata.org`, which holds the scholarly
  articles since the May 2025 graph split.
- OpenAIRE `ResearchProductsFilters` accepts `ror_id` (wire name `rorId`).

### Fixed

- The HTTP cache key now includes a per-call `Accept` header, so two
  content-negotiated requests for one URL (as the DOI client makes) no
  longer share a cache entry. Requests without a per-call `Accept` keep
  their old keys, so existing caches stay valid.
- The SPARQL resource built its endpoint from a fixed host and ignored the
  query client's base URL.

### Changed

- `NullUnwrapper.results` keeps list members that are not objects instead
  of dropping them, so model validation or `on_error` sees a malformed
  record rather than a silently shorter page.
- The `OpenAlexSettings` docstring now states what `mailto` does since
  OpenAlex removed the polite pool.

## [0.19.1] - 2026-12-15

### Fixed

- The response cache no longer breaks on compressed responses. It stores
  the decoded body, but it kept the `Content-Encoding`, `Content-Length`,
  and `Transfer-Encoding` headers, so a replayed gzip response failed
  with `httpx.DecodingError`. The cache now drops those headers when it
  stores a response and when it replays one, so entries written by 0.19.0
  replay correctly too.

## [0.19.0] - 2026-12-15

### Added

- Export writers in the new core package `bibliofabric.export`:
  `to_bibtex`, `to_ris`, `to_wos` (Web of Science tagged plaintext), and
  `to_bibliometrix` (rows in the column layout of openalexR's
  `oa2bibliometrix()`). They read `ExportRecord`, a source-neutral record,
  and convert any client's work model through the `as_record` dispatch.
  The writers are lossy; the new export page lists what each format drops.
- `as_record` adapters (`bibliofabric.<client>.export`) for the work models
  of openalex, crossref, datacite, doi, zenodo, semanticscholar, europepmc,
  pubmed, arxiv, rxiv, dblp, hal, inspirehep, core, openaire, nasads, base,
  osfpreprints, figshare, dryad, dataverse, openlibrary, and opencitations,
  and for the new book and biomedical clients below.
- `bibliofabric.references`: `check_references` resolves references (a
  DOI, title metadata, or a raw citation string) against Crossref,
  OpenAlex, and the DOI proxy. Each result carries a status (`verified`,
  `mismatch`, `not_found`, or `error`), the disagreeing fields with their
  severity, and a `major` or `minor` label. A throttled or failed lookup
  reports `error`, never `not_found`. `checked_bibtex` builds a BibTeX
  entry from Crossref metadata and lists what OpenAlex disputes. Both have
  sync twins (`check_references_sync`, `checked_bibtex_sync`).
- Retraction Watch CSV loader on `CrossrefClient` as
  `client.retraction_watch`: `download()` streams the daily export from the
  `crossref/retraction-watch-data` GitLab repository to a path, and
  `iter_rows()` yields typed `RetractionWatchRecord` rows with reasons,
  retraction nature, normalized DOIs, and the paywall flag. The pure
  readers `parse_retraction_watch()` and `iter_retraction_watch_rows()`
  parse a landed copy.
- New clients: `bibliofabric.opentextbooklibrary` (Open Textbook Library),
  `bibliofabric.icite` (NIH iCite citation metrics by PMID),
  `bibliofabric.doab` and `bibliofabric.oapen` (DOAB and the OAPEN Library,
  REST search and OAI-PMH, with shared DSpace parsing in the core module
  `bibliofabric.dspace`), `bibliofabric.openstax` (the OpenStax book
  catalog), `bibliofabric.pubtator` (NCBI PubTator 3 annotations,
  search, entity autocomplete, and relations; no key needed),
  `bibliofabric.nssd` (NSSD, the National Social Sciences Database),
  `bibliofabric.yiigle` (Chinese Medical Association journals), and
  `bibliofabric.wanfang` (the Wanfang Data open API; needs
  `WANFANG_API_KEY`, and no live check ran because no key was available).
- `BaseApiSettings.shared_pacing` (off by default). When it is on, clients
  of one source with the same credential and pace settings share request
  spacing and `Retry-After` cooldowns within the process.
- `ZenodoRecordMetadata.language`, and a test fixture from Zenodo record
  24562933 (a CC BY publication with en dashes in its file names).

### Changed

- A page whose envelope key is missing or is not a list now raises
  `APIError` instead of reading as an empty page, in the core unwrappers
  and in twenty client unwrappers. Records in a list that are not objects
  now reach validation instead of being dropped, so `on_error="skip"`
  counts them as failures. A live empty search on each affected client
  still returns an empty page. A `Retry-After` on a 429 now also defers
  the other requests of the same rate class.
- Every client constructor takes a keyword-only
  `cache: ResponseCache | None = None` (next to `http_client`). A cache
  passed by the caller stays caller-owned: the client neither closes nor
  clears it. `None` keeps the settings-driven default behavior.
- Cache-hit listeners: `client.add_cache_hit_listener(fn)` calls `fn` with
  a sanitized `httpx.Request` copy (query values replaced with `***`,
  credentials headers stripped) once per fresh cache hit; revalidation
  requests do not notify. `remove_cache_hit_listener` detaches one, and
  `aclose()` clears them. Registered in `PLUMBING_METHODS`, available on
  every client.
- `OpenAlexClient.text(title, abstract=None) -> TextAboutness`: the
  aboutness route (`GET /text`) with typed keywords, primary topic,
  topics, and concepts with their scores.
- `OpenAlexWorksResource.reference_lines(work_id) -> list[ReferenceLine]`:
  the printed-reference lines of a work (`raw_reference_string`, `raw_doi`,
  `work_id`) from `GET /works/{id}/references`.
- New client `bibliofabric.ols` (EBI Ontology Lookup Service 4, keyless):
  `search(q, *, ontology=None, exact=False, rows=None)` and
  `select(q, *, ontology=None, rows=None)` over the Solr routes, and
  `terms.get(ontology, iri)` for single terms with synonyms. Term IRIs
  are percent-encoded twice because the Tomcat front end decodes the path
  once. `OlsTerm` carries `iri`, `label`, `ontology_name`, `obo_id`,
  `short_form`, `description`, and `synonyms`, with `extra="allow"`.

### Fixed

- OpenAIRE: DOI lookups through `get()` and `batch_get_by_doi()` send
  `filter=pids.value:...` again; Graph v4 dropped the `ids.*` filter
  family and answered 400 Unknown filter field. Filter-model fields that
  left the live `?filter=help` lists were renamed to their new wire names
  (#26).
- OpenAIRE: plain dict filters in `relations()` and `iterate_relations()`
  validate into `LinksFilters`, so the snake_case spelling of a field
  reaches the API as the parameter the route expects, and unknown keys
  raise an error naming the valid ones (#27).
- Semantic Scholar: `batch_get` keys records by every requestable id form
  (`DOI:`, `PMID:`, `PMCID:`, `ARXIV:`, `CorpusId:`) found in
  `externalIds`, not by `paper_id` alone; DOIs match case-insensitively
  (#28).

## [0.18.0] - 2026-12-11

### Added

- Typed CERIF-XML parsing for the OAI-PMH harvester. With the
  `oai_cerif_openaire` metadata prefix (OpenAIRE Guidelines for CRIS
  Managers, CERIF-XML profile) `OaiRecord.cerif` carries a typed
  `CerifPublication`, `CerifPerson`, `CerifOrgUnit`, `CerifProject`, or
  `CerifProduct` parse; the models and `CerifEntity` are exported from
  `bibliofabric`. The parser matches element names, tolerates unknown
  elements, and answers `None` for entity types without a model.
  `oai_dc` parsing is unchanged. The OAI-PMH docs page has a new section
  on harvesting CERIF from a Pure repository such as the University of
  Twente's (`https://ris.utwente.nl/ws/oai`).

## [0.17.0] - 2026-12-11

### Added

- Opt-in HTTP response cache on `BaseApiClient`. Pass a cache to the
  constructor (`MemoryCache` or `SqliteCache`, both exported from
  `bibliofabric`) or set `cache_enabled` in settings; off by default.
  Only successful non-streamed `GET` responses are stored, keyed on the
  method and the credential-free URL, so API keys never reach the key or
  the stored record. Stale entries with an `ETag` or `Last-Modified` are
  revalidated with `If-None-Match` / `If-Modified-Since`; a `304` refreshes
  the entry and answers with the cached body, a `200` replaces it.
  `Cache-Control: no-store` responses are never stored.
- `BaseApiSettings.cache_ttl` (seconds a cached `GET` stays fresh, default
  one week) with tier defaults per client: 30 days for the registry clients
  (ROR, ISSN Portal, DOAJ, GLEIF, Wikidata, lobid-GND, VIAF, MeSH RDF,
  re3data, Identifiers.org, JUFO, Mir@bel, Open Policy Finder, HK-dir) and
  1 day for the citation-count clients (OpenCitations, Semantic Scholar).
- `BaseApiSettings.cache_sqlite_path`: file of a SQLite cache (WAL, mode
  `0600`, zlib-compressed bodies) used when `cache_enabled` is set.
- Response listeners skip fresh cache hits (nothing was sent) and see the
  real revalidation response (`304` or `200`); documented in
  `add_response_listener`.
- New docs page `docs/bibliofabric/caching.md` (enable, TTL tiers,
  revalidation, what is not cached).

## [0.16.0] - 2026-12-11

### Added

- `bibliofabric.PLUMBING_METHODS`: the `BaseApiClient` plumbing method names
  (`request`, `stream`, `download`, `aclose`, the response-listener pair,
  and the async context methods). Introspection tools that expose client
  methods (the dashboard Explore catalog) treat these names as internal,
  including on subclasses that override them.
- `BaseApiClient.remove_response_listener(listener)` removes a listener
  added with `add_response_listener`.
- re3data, JUFO, and Mir@bel filter models accept extra fields
  (`extra="allow"`), so route parameters without a declared field travel
  as their own query parameter.
- OpenAlex: `_normalize_id` (and therefore `batch_get`) accepts arXiv
  inputs (`arxiv:`, `https://arxiv.org/abs/...`) and GRID site URLs.
- Late entries for earlier releases: openlibrary and lobidgnd id
  validation raise `ConfigurationError` (previously a bare `ValueError`).

- OAI-PMH: `OaiPmhResource.iterate_pages(verb, ...)` walks one
  `ListRecords`, `ListIdentifiers`, or `ListSets` chain and yields
  `OaiPage` objects with the parsed items, the serialized `<record>`
  elements (`include_raw=True`), the resumption token with `cursor` and
  `complete_list_size`, and `response_date`. It resumes from a saved token.
  `noRecordsMatch` and `noSetHierarchy` end the walk with one page whose
  `error` holds an `OaiError` (#22).
- New exceptions `OaiRequestError` (carries `.code` and `.oai_message`) and
  its subclass `BadResumptionTokenError`, which marks a harvest that you can
  restart from the first page.
- `QueryDialect.window_cap` for APIs that cap `offset + page_size` rather
  than the start offset. Crossref (10000) and DOAJ (1000) use it.
- JCT: `agreements.fetch()` returns the bytes and the rows of the
  agreement index, and `AgreementIndex` is exported (#23).
- `BaseApiClient.add_response_listener(listener)` calls a function with
  every HTTP response of a client instance, retries and error responses
  included, before status errors raise. A caller can keep the raw bodies
  behind parsed models without subclassing the client.
- OpenAlex: `WorkIds.arxiv` holds the arXiv id that OpenAlex merged into a
  work, typically the preprint of a version of record.
- Crossref: the pool of the last request is the public `last_pool`
  property.
- The package root exports the OAI-PMH harvester:
  `bibliofabric.OaiPmhResource` and its sync twin
  `bibliofabric.OaiPmhSyncResource`.

### Changed

- **Breaking:** OAI-PMH error codes other than `idDoesNotExist`,
  `badArgument`, `badVerb`, and `cannotDisseminateFormat` raise
  `OaiRequestError` instead of `ConfigurationError`; `badResumptionToken`
  raises `BadResumptionTokenError`.
- **Breaking:** `resolve_settings` raises `ConfigurationError` for an
  override keyword that names no settings field instead of dropping it.
- **Breaking:** relative request paths always join the client's base URL;
  an injected `http_client` with its own `base_url` no longer diverts them.
- **Breaking:** Lobid-GND `download_jsonl()` needs `query=` or
  `all_records=True`, so a missing query no longer streams the whole GND
  corpus.
- `iterate()` and `collect()` stop at a dialect's offset or window cap and
  log a `WARNING` naming the cap and the records served; an explicit
  `search(page=...)` past the cap still raises `ConfigurationError`. This
  replaces the per-client raises in Crossref, ROR, and DOAJ.
- Page-mode `iterate()` stops with a `WARNING` when a page repeats the
  previous page's records.
- OpenAIRE and UKRI GtR filter models accept unknown fields
  (`extra="allow"`) and send them to the API.
- `normalize_doi` strips a `#fragment` or `?query` from bare DOIs too.
- `normalize_doi` accepts a resolver URL without its scheme
  (`doi.org/10.1234/abc`) and drops sentence punctuation (`.`, `,`, `;`,
  an unbalanced `)`) from the end of a value that is otherwise a DOI.
- OpenAlex `PublisherIds` declares `grid`.
- `bibliofabric-monitor` moved out of this repository.
- Response listeners run after the quota headers are observed and, on a
  streamed response with status 400 or above, after the error body is
  read. A listener exception propagates as itself and never triggers a
  retry of the upstream request. The listener docstring no longer claims
  that redirect hops invoke listeners; the hops of a followed chain stay
  available via `response.history`. `aclose()` clears the listener list.
- `resolve_settings` rejects an unknown override even when its value is
  `None`, and a reconstructed settings copy keeps `model_fields_set`
  accurate, so `uniform_pace_clears_rate_limits` still clears
  `rate_limits` after an override.
- Semantic Scholar, NSF Awards, and Zenodo declare their search window as
  `QueryDialect.window_cap`: `iterate()` and `collect()` now stop cleanly
  with a warning before the failing page instead of crashing mid-walk
  (previously a `ConfigurationError` in Semantic Scholar and NSF Awards,
  HTTP 400 in Zenodo). The explicit-`search()` error messages are
  unchanged.
- `list_sets`, `list_identifiers`, and `list_records` treat a blank
  `resumption_token` as absent, and `iterate_pages` ends the walk on one
  without sending a request.

### Fixed

- OAI-PMH: `iterate_pages("ListSets")` no longer sends `metadataPrefix`
  or accepts `from_`/`until`/`oai_set` (OAI-PMH 2.0 section 4.6); a
  multi-page resumption-token cycle ends the walk with a warning instead
  of looping forever; an `<error>` element without a `code` attribute
  raises `OaiRequestError` instead of being ignored; and every OAI error
  carries the `request` and `response` of the failed call.
- `normalize_doi` peels trailing punctuation one character at a time, so
  a balanced parenthesis inside the name survives prose punctuation
  (`10.1234/abc(x).` stays `10.1234/abc(x)`), and `http(s)://www.doi.org/`
  URLs are accepted.
- lobidgnd: `download_jsonl()` accepts `filters=` (or a `q`/`filter` in
  `params=`) without `query=`, and a whitespace-only `query` raises
  `ConfigurationError`.
- OpenCitations: `_bare_doi` strips resolver-URL fragments and queries,
  lowercases preserved `#`/`?` suffixes of bare DOIs, and no longer
  deletes mid-DOI punctuation before the suffix.
- NASA ADS: a range string with leading whitespace (`" [2012 TO 2013]"`)
  is no longer double-bracketed.
- OpenAIRE, ClinicalTrials.gov, CORE, and Open Policy Finder unwrappers
  raise `APIError` on a malformed response envelope instead of returning
  `[]`, and OpenAIRE `item()` raises `APIError` instead of a bare
  `ValueError` (a breaking change for callers catching `ValueError`).
- DOAJ: `get()` on a non-object body names the model in the
  `ValidationError` (was `"ModelMetaclass"`).
- Figshare: non-array/object envelope errors carry `model_name`, and
  record validation applies the declared-key guard like the core.
- `decode_xml` recognizes UTF-16 BOMs and whitespace around
  `encoding =` in the XML declaration.
- Semantic Scholar `RecommendationsResource.for_list` rejects a bare
  string of ids instead of splitting it into characters.
- MeSH: `iterate()` no longer rejects a query that mentions `LIMIT` or
  `OFFSET` inside a comment, string literal, or IRI.
- `iterate()`/`collect()` stop logs report the records served after
  `on_error="skip"`, not the raw count. Wikidata `batch_get`-style
  `on_error` validation reuses the core check.
- `decode_xml` parses the raw bytes when the body names its own encoding,
  so a wrong charset header no longer corrupts the text.
- Identifiers.org no longer loops forever on an unpaged answer of 1000 or
  more records.
- Europe PMC `Article.hit_count` reads `hitCount`; DataCite scoped `dois()`
  helpers keep the caller's `params=`; NASA ADS sends bare `A TO B` ranges
  as `[A TO B]`; Wikidata sends boolean parameters as `yes` and `no`.
- Mirabel, re3data, dblp, Figshare, and Software Heritage raise on
  wrong-shaped bodies instead of returning empty results.
- HAL blank ids raise `ConfigurationError`, and instance lookups find ids
  past the first page.
- Download chunk writes run in a worker thread in the async client.
- Docs state that `Retry-After` is honored above `max_retry_wait`.

### Removed

- bibliocanon and the local dashboard moved to their own repository,
  [utsmok/bibliocanon](https://github.com/utsmok/bibliocanon). This
  repository now holds the `bibliofabric` package only.

## [0.15.0] - 2026-12-09

### Added

- OpenAPC: a new `bibliofabric.openapc` client reads the versioned release
  archive on Zenodo (concept record 6883472). `releases.latest()`,
  `releases.list()`, and `releases.resolve(version=, record_id=)` return
  releases with version, date, and record id; `files.download_archive()`
  streams the release zip through the Zenodo client; `open_archive()` reads
  the five harvest CSVs (`apc_de`, `transformative_agreements`, `contracts`,
  `additional_costs`, `bpc`) as raw bytes or row iterators keyed by the
  `master`-branch headers, one CSV at a time. Sync twins ship along.
- JCT: a new `bibliofabric.jct` client reads the cOAlition S Journal Checker
  Tool's CC0 transformative-agreement data: the agreement index and the
  per-agreement journal and institution sheets, as verbatim typed rows with
  the raw bytes for landing.

## [0.14.0] - 2026-12-09

### Added

- OpenAIRE: `packages/bibliofabric/examples/openaire/check_filters.py` fetches
  the live `<endpoint>?filter=help` lists for all five V4 endpoints and
  reports filter or sort names the models carry that the API does not know
  (exit 1) plus API filter names the models lack (informational). The Graph
  API renamed its filter, sort, and facet fields on 2026-12-09 and answers
  400 `Unknown filter field` for the old names, so this drift now fails at
  request time; run the script after an upstream change.

### Changed

- **Breaking:** OpenAIRE: the V4 filter models match the API's renamed
  filter fields (2026-12-09). Every alias now comes from the live
  `<endpoint>?filter=help` list, and a renamed field got a Python name
  derived from its new wire name: dots and camelCase humps become
  underscores (`funding.funder.shortname` is `funding_funder_shortname`),
  with `default_search` (wire `default`) the one exception because
  `default` is a Python keyword. Renamed fields (old Python name -> new):
  - `ResearchProductsFilters`: `ids_original` -> `original_ids`
    (wire `originalIds`), `ids_pid` -> `pids_value`, `instance_type` ->
    `instances_type`, `subjects` -> `subjects_subject_value`, `title_search`
    -> `main_title`, `abstract_search` -> `descriptions`,
    `authorships_author_fullname` -> `authors_full_name`,
    `authorships_author_orcid` -> `authors_pid_id_orcid`,
    `authorships_institutions_ror` -> `organizations_pids_value`,
    `authorships_countries` -> `countries_code`, `authorships_continent` ->
    `country_continent`, `has_license` -> `has_licence` (wire `hasLicence`),
    `best_oa_rights` -> `best_access_right_label`, `oa_color` ->
    `open_access_color`, `impact_influence_class` ->
    `indicators_citation_impact_influence_class`, `impact_popularity_class`
    -> `indicators_citation_impact_popularity_class`, `impact_impulse_class`
    -> `indicators_citation_impact_impulse_class`, `impact_citation_count_class`
    -> `indicators_citation_impact_citation_class`, `impact_citation_count`
    -> `indicators_citation_impact_citation_count`, `host_datasource_id` ->
    `instances_hosted_by_key`, `collected_from_id` -> `collected_from_key`,
    `grants_project_id` -> `projects_id`, `grants_code` -> `projects_code`,
    `grants_funder_short_name` -> `links_funding_funder_shortname`,
    `grants_funding_stream_id` -> `funding_stream_id`,
    `affiliations_organization_id` -> `organizations_id`,
    `communities_id` -> `communities_code`, `language` -> `language_label`.
  - `ProjectsFilters`: `funder_short_name` -> `funding_funder_shortname`
    (wire `funding.funder.shortname`), `title_search` -> `title`,
    `keywords_search` -> `keywords`, `funding_level_0_id` ->
    `funding_level0_id` (wire `funding.level0.id`; likewise `level1`/`level2`),
    `continent` -> `country_continent`, `oa_mandate_publications` ->
    `open_access_mandate_for_publications`, `organizations_id` ->
    `organization_id` (wire `organizationId`), `organizations_name` ->
    `organization_name`, `organizations_country` -> `organization_country`,
    `communities_id` -> `community_id`.
  - `OrganizationsFilters`: `legal_name_search` -> `legal_name`,
    `legal_short_name_search` -> `legal_short_name`, `country` ->
    `country_code` (wire `countryCode`), `continent` -> `country_continent`,
    `communities_id` -> `community_id`, `collected_from_id` ->
    `collected_from_key` (wire `collectedFrom.key`).
  - `DataSourcesFilters`: `official_name_search` -> `official_name`,
    `english_name_search` -> `english_name`, `eosc_datasource_type` ->
    `eoscdatasourcetype_label`, `jurisdiction` -> `jurisdiction_label`,
    `od_languages` -> `languages`, `organizations_id` -> `organization_id`,
    `communities_id` -> `community_id`, `collected_from_id` ->
    `collected_from_key`, `collected_from_name` -> `collected_from_value`.
  - `PersonsFilters`: `ids_original` -> `original_id` (wire `originalId`).
  Fields that kept their Python name still changed on the wire where the API
  went camelCase (`has_doi` sends `hasDoi`, `from_publication_date` sends
  `fromPublicationDate`, `project_status` sends `projectStatus`). Plain
  dictionaries have always carried wire names and must use the new ones
  (`{"countryCode": "NL"}`, `{"originalId": "..."}`).
- OpenAIRE: `PersonsResource` ORCID lookups (`get`, `batch_get_by_orcid`)
  resolve through the `originalId` filter, and
  `OrganizationsResource.find_variants` filters with `countryCode`, matching
  the renamed API fields.
- OpenAIRE: sort fields keep their Python snake_case names
  (`sort="start_date:desc"`) but go out in the camelCase wire form the API
  has required since the rename (`sort=startDate:desc`). Sort names are
  listed at `<endpoint>?filter=help` under `sort`; the rename also touched
  facet names, which `facets()` passes through verbatim (see
  `docs/openaire/upstream-quirks.md`).

### Removed

- **Breaking:** OpenAIRE: `ResearchProductsFilters.title_and_abstract_search`
  is gone. The API dropped its `title_and_abstract.search` filter in the
  2026-12-09 rename; `default_search` (wire `default`) covers all-text
  search.

## [0.13.0] - 2026-12-07

### Breaking

- ChemRxiv: the `bibliofabric.chemrxiv` client is removed. The chemrxiv.org
  API retired on 2026-01-21 and its default base URL answers 403.

### Removed

- **Breaking:** the offline `bibliofabric.codemeta` parsers are gone, together
  with the `bibliofabric[codemeta]` extra they needed. The subpackage parsed
  `codemeta.json` (CodeMeta JSON-LD) and `CITATION.cff` (Citation File Format)
  files into typed records without network access. For `CITATION.cff` files,
  use the `cffconvert` package. A `codemeta.json` file is JSON-LD, so standard
  JSON decoding covers most needs.

### Added

- Core: window limits and quota hooks for the rate limiter. A rate class can
  carry a cap of N requests per fixed window (`window_limits`, or
  `max_requests_per_window` with `window_seconds` for the default class).
  Clients that watch quota headers hold a rate class until the reported
  reset once the remaining quota reaches zero. `quota_exceeded` chooses
  between waiting (the default, bounded by `max_quota_wait`) and raising the
  new `QuotaExhaustedError`.
- Core: `QueryDialect` accepts `cursor_header` and `next_cursor_header` for
  APIs that page through request and response headers, `bool_param_style`
  to send filter booleans as `1`/`0`, and `min_page_size`, which raises
  page sizes to the floor in `search()`, `iterate()`, `first()`, and
  `count()` the way `max_page_size` lowers them to the cap.
- Core: `normalize_ark` and `is_ark`, `normalize_swhid` and `is_swhid` (with
  the `SWHID_TYPES` constant), and `normalize_spdx` and `is_spdx` in
  `bibliofabric.ids`, exported from the package root. The SPDX normalizer
  checks the expression structure and ships no license list.
- OAI-PMH: records requested with the `oai_dc` prefix carry a typed Dublin
  Core parse in `OaiRecord.dublin_core`. Other prefixes keep the raw XML
  only.
- rxiv: `details.download_jats()` returns the JATS XML source of one
  preprint version, by `Preprint` or by DOI.
- JUFO: `client.v2` wraps the v2.0 routes: a paged full-record search with
  license and open-access fields, localized labels, and `V2SearchFilters`,
  plus channel records by id. The v1.1 routes are unchanged.
- Gateway to Research: `client.v3` wraps the GTR-3 API: awards, persons,
  organisations, and outcomes with search, paging, typed filters, lookups by
  id, grant reference, and UKPRN, award outcomes, and `/gtrmetadata`.
- NASA ADS: `client.metrics` computes metrics for a bibcode list
  (`compute()`, with `types` and `histograms` selections) or one bibcode
  (`get()`) as typed `MetricsResponse` models. `client.libraries` lists
  libraries and reads one library with its documents, public libraries
  included. `client.vault` reads and executes stored queries. Write routes
  stay out of scope, and no live check ran because no ADS token was
  available.
- Open Library: the new `bibliofabric.openlibrary` client wraps the Open
  Library read API: work, author, and subject search with filter models and
  paging, work, edition, and author records by OLID, ISBN lookups that
  follow the redirect to the edition record, subject pages, the works of an
  author, the editions of a work, and cover URL builders with downloads.

### Changed

- NASA ADS: `search/query` and `search/bigquery` run in their own rate
  classes, capped at the documented daily quotas of 5,000 and 100 requests,
  and the client waits out a spent quota that the `X-RateLimit-*` headers
  report.
- OpenAlex: the client stops sending once `X-RateLimit-Remaining` reports
  the daily credits spent, and waits for the reset or raises
  `QuotaExhaustedError` per `quota_exceeded`.
- Figshare: `iterate()` and `collect()` chain the `x-cursor` header and page
  past the 5,000-record offset limit.
- Mir@bel: filter booleans are sent as `1`/`0` through the dialect instead
  of a client-side helper.
- Gateway to Research: page sizes below 10 are raised to 10 instead of
  raising an error.
- Software Heritage: SWHIDs are validated through the core normalizer when
  route paths are built, so a malformed SWHID raises `ConfigurationError`.

### Fixed

- rxiv: some `details` records carry dates without a padded month or day,
  for example `2026-8-17`, which failed `Preprint` validation for the whole
  page. The date fields of `Preprint` and `PublishedArticle` pad the parts
  before parsing.

## [0.12.1] - 2026-12-04

### Fixed

- Core: a server-sent `Retry-After` is honored exactly; the
  `max_retry_wait` cap bounds only the random-exponential backoff used
  when no header is present. A 429 with `Retry-After: 300` no longer
  retries after 60 seconds.
- OpenAIRE: Scholix `source_pid`/`target_pid` values that carry a DOI
  resolver URL or a `doi:` prefix are normalized to the bare DOI before
  the request. Scholexplorer matches PIDs literally and returned zero
  links for the other spellings; non-DOI PIDs pass through unchanged.
- rxiv: the `DOI ... not recognizable` answer counts as an empty result,
  so `details.by_doi()` and `published.by_doi()` raise `NotFoundError`
  for unknown DOIs as documented instead of `APIError`.

## [0.12.0] - 2026-12-01

### Breaking

- Zenodo: `ZenodoClient.oai` returns the shared `OaiPmhResource`; the
  methods are unchanged. `bibliofabric.zenodo` no longer exports
  `OaiResource`, `OaiSyncResource`, or the `Oai*` models. Use `client.oai`
  and import the models from `bibliofabric.oai`.
- arXiv: `parse_feed` takes the root `Element` that `decode_xml(response)`
  returns instead of the response text.

### Changed

- `Resource.first()` works on resources whose dialect has
  `page_size_param=None`: it drops `page_size` and reads the first record
  of the page at the API's natural size. The `first()` overrides that
  existed only for that case are gone (hkdir, mirabel, re3data).
- OpenAlex: `parent_works[].relationship` and the `/links` `relationship`
  field became `link_type` (upstream, 2026-12-07). The models read both
  field names and map old `/relationships/` ids to `/link-types/`; the
  `parent_works.link_type` and `pull_notice_works.link_type` filters
  replace `parent_works.relationship`. Docs and docstrings use `subwork`
  and `component`, the part-of values OpenAlex announced for
  2026-12-07 in place of `volume` and `part`; values still pass through
  unchanged.

### Added

- `Resource.search_method`: set it to `"POST"` to send `search()`,
  `count()`, `iterate()`, and `batch_get()` chunks as JSON bodies instead of
  query strings. The body comes from the new `_build_search_body(params)`
  hook, which receives exactly what a GET search would send as the query
  string and returns it unchanged by default.
- `Resource._next_cursor(response, body)`: `search()` and cursor-mode
  `iterate()` read the next cursor through it, so a resource can page
  through a response header instead of the body.
- `parse_link_header(value)`, exported from `bibliofabric`: reads an RFC 5988
  `Link` header into a mapping of `rel` token to URL. `None` or an
  unparsable value returns an empty dict.
- `send_sparql(client, endpoint, query, ...)` and
  `run_sparql(client, endpoint, query, ...)` in `bibliofabric._async.sparql`
  and its generated `_sync` twin: the shared sender for SPARQL endpoints.
  The Wikidata SPARQL resource and the OpenCitations `sparql()` methods are
  built on them with unchanged wire behavior.
- `decode_xml(response)`, exported from `bibliofabric`: parses an XML body
  into an `Element` and raises `APIError`, with the body quoted and the
  response attached, when the body is not well-formed XML.
- A shared OAI-PMH 2.0 harvester: `bibliofabric.oai` holds the `Oai*`
  answer models, and `OaiPmhResource` in `bibliofabric._async.oai` (sync
  twin `OaiPmhSyncResource`) serves the six verbs and the two iterators on
  any repository endpoint. `ArxivClient.oai` mounts it on
  `https://oaipmh.arxiv.org/oai` through a second client for that host,
  which shares the settings and the rate budget of the query client.
- ClinicalTrials.gov client (`bibliofabric.clinicaltrials`): study search,
  get, batch, and CSV download; data model metadata, search areas, enums;
  the `/stats` routes; and `version()`, with typed study models derived from
  the upstream OpenAPI document.
- `bibliofabric.inspirehep`: typed async and sync client for the INSPIRE-HEP
  API, covering nine collections, identifier routes (DOI, arXiv, ORCID),
  citation formats, and citing records.
- HAL client (`bibliofabric.hal`): document search over `/search/` with
  offset and `cursorMark` paging, document lookups by docid, HAL identifier,
  DOI, or record URL, portal- and collection-scoped searches, and the
  structures, journals, authors, domains, instances, ANR and European
  projects, metadata, and document type referentials. The client needs no
  credentials and defaults to 3 requests per second.
- `bibliofabric.dblp`: a DBLP client with publication, person, and venue
  search, prefix completions in the page metadata, and full record pages by
  DBLP key.
- GLEIF client `bibliofabric.gleif`: LEI records with the relationship, ISIN,
  and field-modification routes, the autocompletion endpoints, the registry
  code lists, and `export_lei_records()` for CSV, XLSX, and JSON export, with
  the `normalize_lei()` and `is_lei()` helpers of `bibliofabric.ids`
  normalizing and checking the identifier.
- Dryad client (`bibliofabric.dryad`): dataset search, records, versions,
  files, digest lookup, reports, and downloads, which need a Dryad
  application token.
- Figshare client (`bibliofabric.figshare`): articles, collections, projects,
  the category, license, and item type vocabularies, and file downloads, with
  optional token auth for private records.
- NIH RePORTER client (`bibliofabric.nihreporter`): project and publication
  searches with criteria nesting, field selection, offset paging, and batch
  reads by application id on projects and by PMID or core project number on
  publications.
- Dataverse client (`bibliofabric.dataverse`): the search API (repeating
  `type`/`subtree`/`fq`, `sort`/`order`), collections (contents, facets),
  datasets with versions, files, typed metadata blocks and raw exports,
  streaming downloads with `format=original`, metadata block definitions,
  server info, and the metrics routes; `DATAVERSE_` settings and the optional
  `DATAVERSE_API_KEY` sent as `X-Dataverse-key`. Write routes are out of
  scope.
- Software Heritage client (`bibliofabric.softwareheritage`): origins,
  snapshots, revisions, releases, directories, contents, known, resolve, raw,
  extid, provenance, metadata, vault, saves, forges, and stats resources for
  the archive.softwareheritage.org API, with a generated sync twin, docs,
  tests, and examples.
- ChemRxiv client (`bibliofabric.chemrxiv`): `ChemRxivClient` and
  `ChemRxivSyncClient` with `items` (search, filters, sort tokens, get, DOI
  lookup), `categories`, `subjects`, `licenses`, and OAI-PMH on `/oai`. The
  chemrxiv.org API retired on 2026-01-21; the client follows the final
  published spec 0.0.102 and the examples point at a live Cambridge Open
  Engage instance through the `base_url` override.
- Open Policy Finder client (`bibliofabric.openpolicyfinder`): the Jisc
  Open Policy Finder API, with funders, funder groups, publishers,
  publisher policies, journals, and the OpenDOAR repository directory as
  the `repository` item type. Typed filter models serialize into the JSON
  `filter` parameter; `limit`/`offset` paging with `search_after` for
  pages past the 10000-record offset window; the CSV `/object_ids`
  directory parses into `ObjectIdEntry` records. Every route needs an API
  key (`OPENPOLICYFINDER_API_KEY`, sent as `x-api-key`).
- `bibliofabric.osfpreprints`: OSF API v2 client for preprints (search,
  filters, files, citations, versions, contributors, subjects,
  identifiers, institutions) and preprint providers (list, preprints,
  licenses, citation styles, subjects, taxonomies, moderators,
  subscriptions, withdraw requests).
- Gateway to Research client (`bibliofabric.ukrigtr`) for the UKRI GTR-2
  API: project, person, organisation, and fund search and records,
  per-entity sub-routes, the merged outcomes stream plus 13 typed outcome
  resources with project-scoped variants, and the configs and examples
  metadata routes. `batch_get` is disabled (upstream ignores id filters)
  and the merged outcomes route supports no `iterate()`/`collect()`
  (upstream repeats records across pages); both raise
  `ConfigurationError`.
- `bibliofabric.core`: client for the CORE API v3 (works, outputs,
  journals, and data providers, with the shared GET and POST search routes,
  aggregates, per-record stats, full text downloads, raw XML records, TEI
  XML, discovery, and recommendations). Built and tested against the
  published OpenAPI document; no live check ran.
- RAiD client: `bibliofabric.raid` talks to the RAiD Federation API
  (`RaidClient`/`RaidSyncClient`, prefix `RAID_`). It searches the
  federated open-access RAiD dataset (`q`, one identifier filter,
  `updatedSince`/`createdSince` sync windows, cursor paging), fetches
  single RAiDs by handle, lists the RAiDs of one service point prefix, and
  reads the service point directory. `normalize_raid()` and `is_raid()` in
  `bibliofabric.ids` normalize and check RAiD handle paths.
- `bibliofabric.nsfawards`: client for the NSF Award Search APIs, with award
  search and filters, award records by id, project outcomes, search facets,
  the v2 lookup vocabularies, and the fiscal-year export files with the
  `iter_export_awards` reader.
- Mir@bel client (`bibliofabric.mirabel`): title search over `/titres` with
  fixed 1000-record offset windows, title and journal-history detail with
  transparent merged-id redirects, publishers by id and IdRef, online-access
  lists by journal or title, the subject taxonomy and its per-journal and
  per-grappe routes, and the partner-scoped `/mes/` routes (unverified,
  needs a partner key). No credentials are needed for the public routes;
  the client defaults to 1 request per second.
- MeSH client (`bibliofabric.mesh`): descriptor, entry term, and
  descriptor-qualifier pair lookups with exact, contains, and startswith
  matching, allowed qualifiers and descriptor details, the queryable years
  and per-resource label lookups, JSON-LD records by id, and the SPARQL
  endpoint with typed SELECT and ASK answers, raw multi-format queries,
  and offset-paged row iteration.
- `bibliofabric.lobidgnd` with `LobidGndClient`, `LobidGndSyncClient`,
  `LobidGndSettings`, the `authorities` resource (search, offset iteration,
  record lookup, `gndIdentifier` batching, autocomplete suggestions, JSONL
  bulk download) and the `reconcile` resource (service manifest and
  Reconciliation Specification 0.2 queries).
- `bibliofabric.identifiersdotorg`: client for the Identifiers.org
  resolution and registry APIs. `resolve()`, `reverse()`, `similar()`,
  `namespace_usage()`, and `download_resolver_dataset()` on the client;
  the `namespaces`, `resources`, `institutions`, and `locations` registry
  resources with their search routes; `iter_resolver_dataset()` reads the
  full registry snapshot (about 2 MB).
- `bibliofabric.codemeta`: pure parsers for `codemeta.json` (CodeMeta
  JSON-LD) and `CITATION.cff` (Citation File Format 1.2.0). `parse_codemeta`
  and `parse_cff` take a mapping, text, or bytes; `parse_codemeta_file` and
  `parse_cff_file` take a path. Every failure raises
  `bibliofabric.ValidationError`. There is no client class: the source has
  no API, so the package ships no client, settings, or sync twin. Adds the
  `pyyaml` dependency.
- `bibliofabric.hkdir`: a client for the DBH kanalregister API
  (`kanalregister.hkdir.no`), which serves the publication-channel tables
  850 to 853 (publishers, journals, and their level per year). Reads run
  one DBH query per request through `search()`, `search_csv()`, and
  `get()`; `download_csv()` streams each whole table and
  `iter_table_csv()` parses it into typed records.
- `bibliofabric.signposting`: a resolver for FAIR signposting. `resolve()`
  reads the typed links of a landing page URL and `resolve_doi()` resolves
  a DOI through doi.org first. Both send `HEAD` (a server that answers 405
  is retried with `GET`), follow redirect hops themselves, parse the
  `Link` header into every typed link with its attributes, and follow a
  `linkset` link into an RFC 9264 JSON or `application/linkset` document.
- `bibliofabric.jufo`: new client for the JUFO publication channel REST API
  v1.1. It covers the search route (`etsi.php`) through the `journals`,
  `book_publishers`, `conferences`, and `channels` resources with lookups
  by ISSN, ISBN prefix, name, conference abbreviation, and type, and the
  single-channel route (`kanava/{id}`) through `channels.get()` and
  `exists()`. The API pages no results, so `count()` is disabled and
  iteration sends one request. A dump reader ships with the client:
  `iter_dump_records()` streams the nightly `massa.json.zip` full corpus, a
  local path or an open binary file object, as validated `Channel` records.
- `bibliofabric.pubmed`: a client for the NCBI E-utilities, the
  programmatic interface of PubMed. `client.ids` wraps `esearch.fcgi`
  (offset paging, `usehistory` support), `client.summaries` wraps
  `esummary.fcgi` (by id and composed history searches), `client.records`
  wraps `efetch.fcgi` (PubmedArticleSet XML parsed into typed
  `PubmedArticle` models), `client.links` wraps `elink.fcgi` (neighbor and
  provider links), and `client.info` wraps `einfo.fcgi`. Optional
  `PUBMED_API_KEY` rides requests through `QueryParameterAuth`; `tool` and
  `email` contact parameters are configurable. The keyless default pace is
  the documented 3 requests per second.
- re3data: `Re3dataClient` and `Re3dataSyncClient` for the re3data API v40
  (Metadata Schema 4.0): filtered repository search (`query` plus the
  `countries`, `subjects`, and `types` array filters, and raw `params` for
  the rest), and full repository descriptions by re3data id. Two requests
  per second by default; no credentials.
- VIAF client: `bibliofabric.viaf` looks up authority clusters by id, LCCN,
  or source-local id (`client.clusters.get`, `by_lccn`, `by_source_id`),
  searches them with CQL in the full 10-per-page and BriefVIAF
  250-per-page schemas (`search`, `iterate`, `collect`, `first`, `count`),
  reads the SRU
  `explain` answer (`client.clusters.explain`), and queries AutoSuggest
  (`client.suggest.clusters`). The parsers `parse_cluster`,
  `parse_search_response`, and `parse_explain` and the `cql()` helper are
  exported. `ViafSyncClient` is the generated sync twin.
- NASA ADS client: `bibliofabric.nasads` searches the ADS Solr index
  (`client.records.search/iterate/count/get`), queries up to 2,000 bibcodes
  per request (`client.records.bigquery`), tokenizes queries
  (`client.tokens.parse`), and exports BibTeX, AASTeX, RIS, CSL, custom,
  and XML formats (`client.exports`). Every route needs an ADS token
  (`NASADS_API_TOKEN`). Built from the published API documentation; no live
  API check ran.
- `bibliofabric.base`, a client for the BASE HTTP interface: SOLR query
  search with facets, field projection, and offset paging (`hits` at most
  125, `offset` at most 999), record lookup by `dcdocid`, and the
  repository directory with per-repository profiles. Access needs a
  whitelisted IP or an apikey (`BASE_API_KEY`); the default pace is the
  documented one request per second.

### Fixed

- Core: errors raised while following redirects or downloading carry the
  request that failed instead of the original one; redirect responses
  close their streams; `HEAD` redirects drop the body headers;
  `decode_xml` names an empty body as the problem and parses bytes when
  the response declares no charset.
- Core: `parse_link_header` lower-cases `rel` tokens and splits quoted,
  escaped link entries; RAiD and LEI normalization accepts the
  handle.net, `raid:`, and single-record spellings; OAuth2 token
  invalidation is locked against a racing refresh; `resolve_settings`
  revalidates the merged settings, so field validators run on the
  updated values.
- OAI-PMH: `harvest()` takes a `limit`, validated like the other limits.
- codemeta: pyyaml moved from the runtime dependencies to a new
  `bibliofabric[codemeta]` extra; the CFF and codemeta parsers raise
  `ConfigurationError` naming the extra when pyyaml is missing and
  `ValidationError` for files that are not UTF-8.
- Thirty-one clients got the same review pass. NASA ADS `get()` quotes
  the bibcode query and caps the page at one record, and its batch
  routes reject a bare bibcode string; GLEIF routes guard negative
  limits and tolerate a null `meta`. The rest of the touched clients
  correct request shapes, page caps, and parsing, each fix with a
  regression test in its suite.

## [0.11.0] - 2026-11-30

### Breaking

- `OpenAlexClient` and `CrossrefClient` expose the rate-limit headers of
  the last response as the public read-only property
  `last_rate_limit_headers`. The private `_last_rate_limit_headers` name
  is gone.
- The module-level `get_settings()` function is removed from every client
  `config.py`. Build settings with the `<Source>Settings` class.
- `walk_pages` in `bibliofabric._async.resources` is private
  (`_walk_pages`).

### Added

- Europe PMC `client.grants` has `count()`, `first()`, and `collect()`.
- ORCID `SolrResult` declares `orcid_id`, `given_names`, and
  `family_names`.

### Fixed

- Wikidata `entities.iterate_ids()` raises `NotFoundError` for an id that
  a successful response leaves out, as its docstring says. With
  `on_error="skip"` the id is recorded in `failures`. Before, the id was
  dropped without a trace.
- `WikidataSettings` sets `uniform_pace_clears_rate_limits`, so an overall
  `max_requests_per_second` also replaces the separate SPARQL pace, as in
  the ROR, Zenodo, Crossref, and OpenAlex settings.
- ISSN `records.count()` raises `ConfigurationError` when the search page
  carries no total, like every other `count()`. It returned 0.
- Europe PMC `articles.get()` and `preprints.get()` raise `NotFoundError`
  when the API answers an unknown id with HTTP 200 and an error list, and
  `exists()` returns `False` for it. Before, `get()` raised
  `ValidationError`.
- Europe PMC `preprints.references()`, `preprints.citations()`, and
  `preprints.full_text_xml()` raise `ConfigurationError` before any
  request, because the API answers 404 or 500 for preprint ids.
- Several docs pages called methods or passed parameters that do not
  exist: Wikidata `suggestions(properties=)` is `property_ids=`, the rxiv
  method table now matches `by_doi()`, `search()`, `first()`, and
  `count()`, and the ROR dumps listing is `releases()`.
  `tests/test_docs_drift.py` now checks every `client.<resource>.<method>()`
  call in the client docs against the real signatures.

### Removed

- The docs site no longer publishes the two internal review documents;
  they moved to `archive/reviews/`. The client pages state upstream
  behavior without the dates of individual test runs.

### Changed

- The sync copies of the tests are no longer committed. The repository
  `conftest.py` generates them before every pytest run, and
  `scripts/unasync.py --check` compares only the twins under `src/`.
- The live API test suite is removed. The example scripts under
  `packages/bibliofabric/examples/` are the live checks.
- The thirteen per-client settings test files are replaced by one
  parametrized module, `packages/bibliofabric/tests/test_settings_matrix.py`.
  Handwritten tests that differed only in a literal value are now one
  parametrized test with a row per literal, and tests that repeated every
  assertion of another test are removed.

## [0.10.0] - 2026-11-29

This release redesigns the public API in one step. Code written for 0.9
needs changes; the list below names every rename. No old name is kept as an
alias.

### Breaking

Core:

- `ResourceClient` is `Resource`. Sync twins add `Sync` before the kind
  word: `BaseApiSyncClient`, `SyncResource`, `WorksSyncResource`,
  `OpenAlexSyncClient`.
- Every resource class is named `<Concept>Resource` (`WorksResource`,
  `RecordsResource`), without a source prefix. Client-specific resource
  bases are no longer exported.
- Hook and helper methods are private: `_build_filter_params`,
  `_format_sort`, `_build_batch_params`, `_default_params`, `_search_path`,
  `_normalize_id`, `_record_keys`, `_item_path` on resources, and
  `_rate_class`, `_on_response`, `_is_retryable`, `_parse_json`,
  `_default_headers`, `_unwrapper` on clients.
- Client packages no longer re-export the core exceptions, `Page`,
  `get_settings`, unwrappers, dialect objects, or internal constants. Import
  exceptions and `Page` from `bibliofabric`.
- `failures` lists hold `ValidationError` instances (with `.raw`) instead
  of `(dict, Exception)` tuples.
- `count()` raises `ConfigurationError` when the API reports no total.
  `search()` raises when `page_size` is unsupported or when `page` and
  `cursor` are both given.
- `batch_get()` caps each chunk at the resource's `batch_size`;
  `concurrency=None` uses the client's limiter bound.
- `QueryDialect` parameter names default to `None`. `filters_model` is
  gone. Settings objects are frozen, and `get_settings()` no longer caches.
- `unsupported_operation()` stubs are typed `NoReturn`.
- `strip_url_prefix` is no longer exported from `bibliofabric`.

Parameters and return types in every client:

- No resource attribute is named `search`. Search lives on the resource
  whose records it finds: Europe PMC `client.articles.search()`, ORCID
  `client.records.search()` and `client.records.expanded_search()`,
  Wikidata `client.entities.search()`, `client.items.search()` and
  `client.properties.search()`, ISSN `client.records.search()`.
- The field projection is `select` everywhere (was `fields` or `props`),
  rows per page are `page_size` (was `limit` or `rows`), a row offset is
  `offset` (was `start`), and sorting takes one `sort` value such as
  `"submitted_date:desc"` (was `sort_by`/`sort_order`, `sort_field`, or
  `order`).
- Parameters no longer use builtin names: `type` became `entity_type`,
  `annotation_type`, or `value_type`; `format` became `output_format`;
  `filter` became `filters` or `filter_query`; `set` became `oai_set`;
  `property` became `property_id`.
- Methods that return one page return `Page`: ISSN search and LTWA,
  Europe PMC grants and annotations, Semantic Scholar patent citations,
  and the REST search routes of Wikidata.
- Models use snake_case fields with the wire names as aliases (OpenAIRE,
  Semantic Scholar, DOI, Wikidata, Europe PMC). Convenience values are plain
  properties and no longer appear in `model_dump()`.

Per client:

- OpenAlex: `search_scoped(text)` is `search_scoped(query)`,
  `sample(n)` is `sample(sample_size)`, `group_by(group_by)` is
  `group_by(field)`, and `batch_get_by_openalex_id()` is removed (use
  `batch_get(ids)`).
- OpenAIRE: the `auth` parameter is removed (use `auth_strategy=`).
  `get_fields()` is removed (use `batch_get(ids, select=[...])`).
  `research_products.search_links()` and `iterate_links()` are
  `relations()` and `iterate_relations()`; `get_relations_info()` is
  `relation_types()`. Scholix `search_links()` and `iterate_links()` are
  `search()` and `iterate()`, the `_v2` variants are removed, and
  `get_kpi()` is `kpi()`. `group_by()` is removed (use `facets()`).
- Crossref: `CrossRefDate` and `CrossRefType` are `CrossrefDate` and
  `CrossrefType`. `ScopedWorksResource` is removed; `works()` on journals,
  members, types, and prefixes returns a `WorksResource`.
  `facets(facets=...)` is `facets(fields=...)` and `sample(n)` is
  `sample(sample_size)`. Pool selection lives in `CrossrefSettings.pool`.
- ROR: `dumps.list()` is `dumps.releases()`. `find_by_external_id()` and
  `find_by_funder_doi()` are `by_external_id()` and `by_funder_doi()`.
  `OrganizationFilters` fields lose the doubled words
  (`country_country_code` is `country_code`).
- Zenodo: `ZenodoRecordsClient` and `ZenodoCommunitiesClient` are
  `RecordsResource` and `CommunitiesResource`. `ZenodoFiles.keys` is
  `filenames`. `export(id, format)` is `export(id, output_format=)`. The
  OAI methods take `oai_set=`, and `metadata_prefix` defaults to `oai_dc`.
  `OaiError` is removed.
- DataCite: `dois()` on clients, providers, repositories, and prefixes
  takes the explicit search keywords instead of `**kwargs`.
- OpenCitations: `meta.author()` and `meta.editor()` are `by_author()` and
  `by_editor()`. `SparqlTerm` is `SparqlBindingValue`, from
  `bibliofabric.sparql`.
- DOI: `handle(type=)` is `handle(value_type=)`. `AgencyAnswer.RA` is
  `agency`, `AgencyAnswer.DOI` is `doi`, and `HandleRecord.responseCode`
  is `response_code`.
- Semantic Scholar: `papers.batch()` and `authors.batch()` are removed;
  `batch_get()` uses the POST batch routes. `datasets.latest()` is removed
  (use `release("latest")`). `papers.iterate()` walks the bulk route by
  default (`via="search"` keeps the relevance search). `PatentCitations` is
  removed.
- ORCID: `client.record` is `client.records`; `client.search` and
  `client.expanded_search` are removed (see above), and `csv()` takes
  `select=`, `page_size=`, and `offset=`. `NormalizationError` is
  `NormalizationFailure`. The `text()` helper is removed. Single-item
  readers return typed models instead of dicts.
- Europe PMC: the `SearchResult` model is `Article`. `client.search` is
  merged into `client.articles`, and `fields()` there is `index_terms()`.
  Y/N flags are `bool`. `AnnotationPage` is removed.
- Wikidata: `client.search` is removed (see above).
  `WikidataQueryClient` is private.
- DOAJ: `get_by_id()` is removed; `get()` accepts an ISSN, a DOI, a DOAJ
  id, or a doaj.org URL.
- ISSN: `client.search.page()` is `client.records.search()`, and
  `ltwa.page()` is `ltwa.search()`. `SearchPage` and `LtwaPage` are
  removed.
- arXiv: `search(start=)` is `search(offset=)`. `ArxivEntry.version` is
  `version_number`, and `published` and `updated` are `datetime`. The
  constants carry the `ARXIV_` prefix.
- bioRxiv and medRxiv: `details.get()` and `published.get()` are
  `by_doi()`. `published.biorxiv()` and `by_publisher()` are
  `search_biorxiv()` and `search_by_publisher()`. `server` is a keyword
  that defaults to `biorxiv`. Dates are `datetime.date`, and statistic
  years are `int`.

### Added

- Every client constructor takes `mailto=`, and the clients with
  credentials take them as keywords: `ZenodoClient(api_token=)`,
  `SemanticScholarClient(api_key=)`, and
  `OrcidClient(access_token=, client_id=, client_secret=)`.
  `CrossrefClient` takes `http_client=`.
- `Page` iterates over its records and supports `len()`; its `total`,
  `next_cursor`, and `page` fields have defaults.
- New core modules: `bibliofabric.concurrency` (`Limiter`, `run_bounded`,
  `maybe_await`), `bibliofabric.filters` (`serialize_filter_params` and the
  filter type aliases), and `bibliofabric.sparql` (SPARQL result models).
  `SafeInt`, `NullUnwrapper`, and `TokenAuthMethod` are exported from
  `bibliofabric`.
- `batch_get(params=...)`, and `exists()` falls back to `GET` when the API
  answers `HEAD` with 405 or 501.
- Every disabled method names the call that works, for example
  `Use client.articles.search(query=...) instead.`
- More id forms: Europe PMC and PubMed URLs, `PPR` preprint ids,
  semanticscholar.org URLs, bioRxiv content URLs, doaj.org URLs, and the
  printed `ISSN 2049-3630` form.
- New methods: rxiv and ISSN `first()` and `count()`, arXiv `exists()`,
  Zenodo vocabulary `collect()`, `first()`, and `count()`, Europe PMC
  `preprints.get()` and `exists()`, and DOAJ `Article.year`,
  `Article.abstract`, and `Article.journal_title`.
- Examples: `sync_quickstart.py` for Crossref and ROR.

### Fixed

- `batch_get()` raises `ConfigurationError` on a resource without a batch
  route, and when given a bare string instead of a list of ids.
- Unsupported methods on OpenAlex and OpenAIRE `links`, DataCite
  `batch_get()`, and ROR `search(query=, advanced=)` raise before any
  request. Zenodo `export()` rejects an unknown format before the request.
- DOAJ `iterate()` stops at the 1,000-record cap with a warning instead of
  raising.
- Wikidata entities no longer leak a redirect marker into
  `model_extra`.
- Semantic Scholar patent search sends `/patent/search`.
- The default filter serialization joins list values with commas instead
  of sending their Python repr.

## [0.9.1] - 2026-11-29

### Changed

- The package README and the documentation site are reorganized around
  using the clients. The site has one Crossref quick start, a guide for
  setup, settings, paging, search, identifiers, errors, and combining
  clients, and a quick start for each client. The guide and client pages
  name only methods, fields, and settings that exist in the package.

### Fixed

- Releases carry provenance again. The publish job signs a PEP 740
  attestation for each file with `pypa/gh-action-pypi-publish`; 0.7.0 to
  0.9.0 were uploaded with `uv publish`, which only uploads attestations
  that already exist.
- Crossref client: `works.batch_get()` filters by `doi` by default. Crossref
  has no `id` filter for works, so the inherited default made every batch
  fail with HTTP 400.
- Crossref client: `batch_get()` on `journals`, `funders`, `members`,
  `types`, `prefixes`, and `licenses` raises `ConfigurationError` before any
  request. Crossref has no `id` filter on those routes, so the inherited
  default made every batch fail with HTTP 400 or 404. The works resources,
  including the scoped ones such as `journals.works(issn)`, keep
  `batch_get()`.
- OpenAlex client: `Award.lead_investigator.affiliation.ids` is a list of
  `InvestigatorAffiliationId` models. Some awards send a list there, and the
  old `str` annotation made `awards.search()` raise `ValidationError` on
  them.
- Europe PMC client: `articles.supplementary_files()` sends
  `Accept: application/zip`. The route answers HTTP 406 to the
  `application/octet-stream` header the method used to send, so every call
  raised `APIError`.

## [0.9.0] - 2026-11-29

### Breaking

- `bibliofabric` is one distribution. The packages `aireloom`, `aletheca`,
  and `stavrophora` are discontinued; their clients ship inside `bibliofabric`
  as `bibliofabric.openaire`, `bibliofabric.openalex`, and
  `bibliofabric.crossref`. The
  [migration guide](https://utsmok.github.io/bibliofabric/migration/) lists
  every rename.
- Client classes carry the name of their source. `AireloomClient`,
  `AireloomSettings`, and `AireloomSyncClient` become `OpenAireClient`,
  `OpenAireSettings`, and `OpenAireSyncClient`; `Aletheca*` becomes
  `OpenAlex*`; `Stavrophora*` becomes `Crossref*`. Environment prefixes
  follow: `AIRELOOM_` becomes `OPENAIRE_`, `ALETHECA_` becomes `OPENALEX_`,
  and `STAVROPHORA_` becomes `CROSSREF_`.
- `OpenAireSettings` renames `openaire_client_id`, `openaire_client_secret`,
  and `openaire_refresh_token` to `client_id`, `client_secret`, and
  `refresh_token`; the environment names become `OPENAIRE_CLIENT_ID`,
  `OPENAIRE_CLIENT_SECRET`, and `OPENAIRE_REFRESH_TOKEN`.
- `OpenAlexSettings` reads the key from `api_key` and `OPENALEX_API_KEY`
  only. The `openalex_api_key` constructor alias and the
  `ALETHECA_OPENALEX_API_KEY` environment name are removed.
- Only `bibliofabric.__version__` exists; client subpackages export no
  `__version__`.
- The default user agent names the client subpackage
  (`bibliofabric.openalex/0.9.0`) instead of the discontinued package.

### Added

- Sixteen client subpackages, each with an async client and a generated sync
  twin: `bibliofabric.openalex` (OpenAlex), `bibliofabric.openaire` (OpenAIRE
  Graph and Scholexplorer), `bibliofabric.crossref` (Crossref REST and the
  beta Data Citation API), `bibliofabric.ror` (ROR), `bibliofabric.zenodo`
  (Zenodo and OAI-PMH), `bibliofabric.datacite` (DataCite REST and GraphQL),
  `bibliofabric.opencitations` (OpenCitations Index and Meta),
  `bibliofabric.doi` (DOI registration agencies, content negotiation,
  Handles), `bibliofabric.semanticscholar` (Semantic Scholar),
  `bibliofabric.orcid` (ORCID public API), `bibliofabric.europepmc`
  (Europe PMC), `bibliofabric.wikidata` (Wikidata), `bibliofabric.doaj`
  (DOAJ), `bibliofabric.issn` (ISSN Portal), `bibliofabric.arxiv` (arXiv),
  and `bibliofabric.rxiv` (bioRxiv and medRxiv). Thirteen of them were never
  released as separate packages.
- Runnable example scripts for every client under
  `packages/bibliofabric/examples/<client>/`, each with a README; every
  client's docs index links its folder.
- OpenAire client: `research_products.get()` accepts a DOI (bare or as a
  resolver URL) and `persons.get()` accepts an ORCID iD. Both resolve through
  the `ids` filters and raise `NotFoundError` when nothing matches; internal
  OpenAIRE ids keep the by-id route.
- Crossref client (changes after `stavrophora` 0.5.0):
  `client.data_citations.iterate()` accepts `limit=`, `cursor=` (the 0-based
  page number to resume from; `Page.next_cursor` holds it as a string),
  `on_error=` / `failures=` for skipping invalid records, and
  `on_page(page_number, next_page)` for checkpoints (async callbacks are
  awaited), plus `collect()` and `first()` on the resource.
- Crossref client: `on_response()` also captures the beta route's singular
  `x-rate-limit` header into `last_rate_limit_headers`.
- Crossref client: `UpdateTo` is exported from `bibliofabric.crossref` and
  listed in `__all__`.
- Crossref client: `works.batch_get_by_doi()` raises `ConfigurationError`
  before any request when a DOI lacks the `10.<prefix>/<suffix>` shape.
  Crossref answers the whole batch with HTTP 400 for one malformed DOI.
- `attached_request(response)` exported from `bibliofabric`: returns the
  request that produced a response, or `None` when the response is detached
  (hand-built or mocked), so callers never trip over the `RuntimeError` that
  reading `response.request` raises for detached responses.
- `BaseApiClient.download(path, dest, *, headers=None, follow_redirects=True)`
  (and `SyncBaseApiClient.download`): streams the body into a temporary file
  next to `dest` and moves it over `dest` only after the last chunk arrived,
  so a failed download leaves no partial file and parent directories are
  created when missing.
- `unsupported_operation(name)` for `ResourceClient` subclasses: assigning
  `search = unsupported_operation("search")` makes that inherited entry point
  raise `ConfigurationError` naming the class and method before any HTTP
  call; `batch_size = 0` disables `batch_get` the same way.
- `JsonApiUnwrapper.next_cursor()` accepts `links.next` as a JSON:API link
  object (`{"href": "<url>"}`) in addition to a URL string.
- An error the unwrapper raises from a parsed body (`APIError` for a wrong
  envelope, `NotFoundError` or `RateLimitError` for an error payload answered
  with HTTP 200) carries the request and response of the call when it comes
  from a `ResourceClient` method, with the auth strategy's query-parameter
  credentials redacted in the message.

### Changed

- Crossref client (changes after `stavrophora` 0.5.0):
  `data_citations.search()` and `data_citations.iterate()` take `page_size=`
  instead of `rows=`; the wire parameter stays `rows`.
- Crossref client: a malformed beta data citations envelope (no `message`
  object, or `total-results` / `next-page` that is neither an integer nor a
  digit string) raises `APIError` with the request and response attached
  instead of `ConfigurationError` or a raw `ValueError`.
- Crossref client: `Work.retractions` matches `updated-by` entries
  case-insensitively, and `Work.is_retracted` returns `False` when a
  `reinstatement` entry is dated after the newest retraction.
- Crossref client: `CrossrefSettings.plus_token` is hidden from `repr()`; the
  value stays readable on the attribute.
- Crossref client: removed the local `SafeStrList`; models use
  `bibliofabric.SafeList[str]`, which behaves the same. `SafeInt` and
  `IdSafeStr` moved to `bibliofabric.crossref.models.base`.
- With `follow_redirects=True`, a redirect that changes the origin (scheme,
  host, or port) no longer carries headers or query parameters that an auth
  strategy added, so credentials never cross to another host; httpx by itself
  strips only `Authorization`, `Cookie`, and `Proxy-Authorization`.
  Caller-supplied `Authorization` and `Cookie` headers are still dropped on
  origin changes as httpx does. Redirects are followed hop by hop, up to the
  http client's `max_redirects`, and its cookie jar still fills the `Cookie`
  header of every hop.
- `ResourceClient.get()` raises `ValidationError` (request and response
  attached) when the unwrapped item contains none of the keys the model
  declares, after alias resolution. `search()`, `iterate()`, `collect()`,
  `first()`, and `batch_get()` treat such records as validation failures:
  raised by default, or skipped into `failures` with `on_error="skip"`,
  instead of validating them into models whose every field holds its default.
  Models that declare no fields keep working.
- `BaseApiClient.get_json()` forwards `timeout`, `retry`, and
  `follow_redirects` to `request()` like every other call.
- `ClientCredentialsAuth.invalidate_token(failed_token=None)` clears the
  cached token only when it still holds that token; `BaseApiClient` passes
  the rejected token on HTTP 401, so two concurrent 401s cannot drop a token
  another request has already replaced.
- `normalize_arxiv()` lowercases the whole id, so the version suffix
  normalizes too (`1706.03762V1` to `1706.03762v1`).
- `normalize_issn()` accepts ISSN Portal URLs such as
  `https://portal.issn.org/resource/ISSN/2049-3630`.
- `ResourceClient.search()` and `iterate()` raise `ConfigurationError` for
  `page_size` below 1 before any request, instead of sending it upstream.
- A redirect loop under `follow_redirects=True` raises `NetworkError` (the
  `httpx.TooManyRedirects` is kept as `__cause__`) instead of leaking the
  httpx exception, in `request()`, `get_json()`, `stream()`, and `download()`.
- `AuthStrategy.invalidate_token()` takes a `failed_token` argument. A custom
  auth strategy written against the old zero-argument signature raises
  `TypeError` on an HTTP 401 and must add the parameter.

### Fixed

- OpenAire client (fix after `aireloom` 0.9.1): the client imports with
  pydantic 2.9.0, the declared floor of `bibliofabric`. The three filter type
  aliases are plain `TypeAlias` assignments again: pydantic builds a schema
  from a `type` statement (PEP 695) only from 2.10 on, so the import failed
  with 2.9.
- Crossref client: `client.data_citations` resolves `/beta/datacitations`
  against the base URL's parent directory, so a custom `base_url` path prefix
  (for example `https://mirror.example.org/crossref/v1`) is preserved instead
  of stripped.
- Crossref client: `data_citations.iterate()` validates `page_size`, `limit`,
  `on_error`, and `cursor` before the first request, stops on an empty page,
  and stops when `next-page` repeats or moves back instead of looping forever.
- `_search_params()` no longer calls `search_path(None)` and no longer
  compares path results to decide whether `query=` is supported. It checks
  whether the subclass overrides `search_path`, so a subclass may map `None`
  or `""` to a wildcard and may reject `None` itself without breaking valid
  queries.
- Identifier normalizers strip `#fragment` and `?query` parts before trailing
  slashes; `normalize_isbn()` and `normalize_isni()` accept resolver URLs
  with trailing slashes; `normalize_ror()` also strips
  `http://www.ror.org/` and `www.ror.org/`; `normalize_wikidata_qid()`
  accepts bare `wikidata.org` hosts and the `Property:` namespace
  (`https://www.wikidata.org/wiki/Property:P31`); digit checks reject Unicode
  digits such as `²` instead of raising `ValueError`; the undocumented
  `gdz:` GND prefix was removed.
- A `User-Agent` set in `default_headers` is no longer dropped in favor of
  the fallback User-Agent injected for a caller-owned `http_client`.
- The test fixture `FakeSettings` pins every settings field explicitly, so
  exporting `USER_AGENT`, `FOLLOW_REDIRECTS`, or `MAX_RETRIES` cannot change
  test behavior.

## [0.8.0] - 2026-11-28

Companion client versions built on this release: aireloom 0.9.1, aletheca 0.5.1,
and stavrophora 0.5.0 (all pinning `bibliofabric>=0.8,<0.9`), and the eleven
Wave 1 libraries.

### Added

- `BaseApiClient.default_headers` property: headers sent with every
  `request()` and `stream()` call, overridden per call by `headers=`.
- `follow_redirects: bool | None = None` on `BaseApiClient.request()` and
  `BaseApiClient.stream()`, overriding `BaseApiSettings.follow_redirects` for
  one call (for example to read the `Location` header of a DOI resolver's 3xx
  response, or to follow content-negotiation redirects).
- `ResourceClient.default_params()` hook: query parameters sent with every
  list, `count()`, and batch request.
- `ResourceClient.search_path(query)` hook: the list route for search,
  `count()`, and batch requests, for APIs that carry the query in the path.
  `query=` is accepted when the dialect has no `query_param` as long as the
  search path uses the query.
- `JsonApiUnwrapper` in `bibliofabric.unwrap`: reads JSON:API envelopes
  (`data`, `meta.total`, and the cursor query parameter in `links.next`).
- Identifier normalizers `normalize_isbn` (ISBN-10 to ISBN-13),
  `normalize_isni`, `normalize_arxiv`, `normalize_pmid`, `normalize_pmcid`,
  `normalize_wikidata_qid`, `normalize_gnd`, and `normalize_viaf`.

### Changed

- `normalize_ror` also strips the `ror.org/` and `https://www.ror.org/`
  prefixes.

## [0.7.0] - 2026-11-27

Companion client versions built on this release: aireloom 0.9.0, aletheca 0.5.0,
and stavrophora 0.4.0 (all pinning `bibliofabric>=0.7,<0.8`).

### Added

- `on_error` (`"raise"` / `"skip"`) and `failures` collector on
  `ResourceClient.search()`, `batch_get()`, `iterate()`, `collect()`, and
  `first()` (#16).
- Concise, sanitized upstream HTTP error body summaries in `APIError` and
  `AuthError` `__str__`, plus `APIError.status_code` and
  `RateLimitError.retry_after` (#18).
- `validate_model()` helper exported from `bibliofabric` (wrapping
  `pydantic.ValidationError` into `bibliofabric.ValidationError` with the
  offending payload attached) and `parse_json()` guarding 2xx JSON decoding.
- `select=` and `params=` passthrough on `ResourceClient.get()` and
  `id: str | int` identifier widening on resource lookups (`get()`,
  `exists()`, `item_path()`).
- `QueryDialect.count_page_size` to control the page size used by `count()`.
- Idempotent-by-default retry policy (`GET`, `HEAD`, `OPTIONS`, `PUT`, `DELETE`)
  with per-call `retry: bool | None = None` override on `BaseApiClient.request()`
  (enabling retries on read-only `POST` batch calls with `retry=True` or
  disabling retries with `retry=False`).
- `BaseApiSettings.follow_redirects` (default `False`) and
  `BaseApiSettings.connect_timeout` (default `None`), plus automatic
  `httpx.Limits` sizing (`max_connections=max(20, max_concurrency * 2)`,
  `max_keepalive_connections=max(10, max_concurrency)`) for owned `httpx`
  clients.
- `BasicAuth(username, password)` and `RefreshTokenAuth(token_url, refresh_token, ...)`
  auth strategies (exported from `bibliofabric` and `bibliofabric.auth`).
- `ClientCredentialsAuth` now supports `scope`, `token_auth_method`
  (`"basic"` or `"post"`), `timeout`, caller-owned `http_client`, and
  `invalidate_token()`.
- Single-retry-on-401 token refresh in `BaseApiClient.request()` and `stream()`
  when the auth strategy exposes `invalidate_token()`.
- Automatic custom credential redaction via `redacted_query_params` and
  `redacted_headers` on auth strategies (`QueryParameterAuth`, `HeaderAuth`,
  `BasicAuth`, `StaticTokenAuth`, OAuth2 strategies), applied to debug logs and
  exception messages.
- `BaseApiClient.on_response(response)` hook called after every HTTP response
  before status errors raise.
- `BaseApiClient.stream(method, path, *, params=None, headers=None, timeout=None)`
  context manager (async and sync) for streaming responses with auth, rate
  limiting, `on_response`, 401 refresh, and error mapping.
- Overridable `ResourceClient._fetch_batch_chunk(field, chunk, *, select=None)`
  hook so `POST`-batch and path-batch clients inherit chunking, deduplication,
  concurrency, validation, `on_error`/`failures`, and keying from `batch_get()`.
- Flexible `QueryDialect`: `page_size_param` may be `None` (unpaged APIs),
  `max_offset` caps page/offset depth, and `ResourceClient(..., dialect=...)`
  allows per-instance dialect overrides.
- Fast-path bulk validation using a lazily cached `TypeAdapter(list[E])` per
  `ResourceClient` subclass on the `on_error="raise"` path, falling back to
  per-record validation on failure so `ValidationError.raw` still attaches the
  offending record.
- Python 3.14 trove classifier in `pyproject.toml`.

### Changed

- `ResourceClient._search_params()` (plus `get()`, `batch_get()`, and
  `iterate()`) now fail fast with `ConfigurationError` when callers pass
  `query`, `select`, `sort`, `cursor`, or `page` against a `QueryDialect` that
  does not declare the corresponding parameter.
- `BaseApiSettings` validates positive/non-negative bounds and finiteness for
  `timeout`, `max_retries`, `max_retry_wait`, `max_requests_per_second`,
  `max_concurrency`, and `rate_limits` entries (allowing `None` to disable
  pacing for a specific rate class).

### Fixed

- Non-starving O(1) `Limiter`: reserves rate-class slots monotonically before
  acquiring concurrency slots so long spacing or 429 backoff sleeps do not
  block sibling classes or workers.
- `ResourceClient.first()` now requests `page_size=1` instead of fetching a full
  default page.
- `ResourceClient.count()` omits the cursor parameter for page/offset and
  hybrid dialects (cursor-only dialects still send `cursor_start`) and honors
  `QueryDialect.count_page_size`.
- Injected `http_client` instances now resolve `base_url` properly and receive
  the configured `User-Agent` header when not already set.
- `ClientCredentialsAuth` uses monotonic clocks for token expiry, handles
  missing/short expiry cleanly, and surfaces token-endpoint errors consistently.
- `normalize_orcid()` strips trailing slashes and validates digit/checksum
  format before hyphenating; `normalize_ror()` strips trailing slashes before
  lowercasing.

## [0.6.0] - 2026-11-26

Overhaul of the public API. Versions of the client libraries after this
release: aireloom 0.8.0, aletheca 0.4.0, stavrophora 0.3.0; they pin
`bibliofabric>=0.6,<0.7`.

### Changed

- Auth strategies implement both method pairs
  (`async_authenticate`/`async_close` and `authenticate`/`close`), so one
  strategy object works with either client variant. `ClientCredentialsAuth`
  lazily creates an `httpx.AsyncClient` or `httpx.Client` per variant, guards
  each variant's refresh with its own lock, and shares the cached token.
- The `bibliofabric.client` and `bibliofabric.resources` module paths are
  gone; import `BaseApiClient`, `ResourceClient`, and `OnError` from the
  package root.
- `ResourceClient.batch_get` bounds its chunk fetches through the shared
  `run_bounded` primitive instead of a local semaphore + `gather`.
- Search text is keyword-only (`query=`), and a string passed in the
  `filters` position raises `ConfigurationError` naming `query=` before any
  request is sent. Before, a positional query was sent as the `page`
  parameter (#12).

### Breaking changes

- Replaced the four resource mixins (`GettableMixin`, `SearchableMixin`,
  `CursorIterableMixin`, `PageIterableMixin`) and `BaseResourceClient` with one
  generic `ResourceClient[E]`, configured by a frozen `QueryDialect`.
  Behavior knobs are now hook methods (`build_filter_params`, `format_sort`,
  `build_batch_params`, `normalize_id`, `item_path`) instead of `_param_*`
  class attributes.
- `request()` always returns `httpx.Response` and raises on status >= 400:
  404 is `NotFoundError`, 429 is `RateLimitError`, 401/403 is `AuthError`,
  other statuses `APIError`. The silent raw-dict/`httpx.Response` fallbacks on
  validation failure are gone; `get()`, `search()`, and `iterate()` raise
  `ValidationError` carrying the rejected payload in `raw`.
- `search()` returns a generic `Page[E]` (results, total, next_cursor, page,
  meta) instead of an API-specific envelope or raw dict.
- `ResponseUnwrapper` methods were renamed to `results`, `item`, `total`,
  `next_cursor`, `meta` (was `unwrap_results`, `unwrap_single_item`,
  `get_next_page_token`, `get_total_results`).
- `BaseApiSettings` was reduced to the fields the client actually reads
  (`timeout`, `max_retries`, `max_retry_wait`, `max_requests_per_second`,
  `max_concurrency`, `user_agent`, `mailto`). Removed caching, pacing, hook,
  and rate-limit-buffer settings; subclasses set their own `env_prefix`.
- Removed: pre/post request hooks, response caching (`enable_caching`,
  `cache_*`, cachetools), rate-limit header pacing, `raw=` flags,
  `on_validation_error` hooks, `expected_model` parameters, `AuthStrategyType`,
  `get_base_settings()`, `DigMixin`/`safe_dig`, `ValidationErrorContext`,
  `BibliofabricRequestError`, `log_config.configure_logging()`, and the
  loguru dependency. The library uses standard `logging` and adds no handlers.
- `batch_get` moved into `ResourceClient` with signature
  `batch_get(ids, field="id", batch_size=None, concurrency=4)`; it returns a
  dict keyed by normalized id and omits missing ids.
- Retries are governed by an overridable `BaseApiClient.is_retryable(response)`
  (default: 429, 500, 502, 503, 504) and honor `Retry-After`, capped at
  `max_retry_wait`; the former lock-held buffer sleep and ignored Retry-After
  are gone.

### Added

- Sync twins generated from the async source (D-17): the I/O modules moved
  into the internal async package, and `scripts/unasync.py` generates the
  committed sync package plus sync test modules. The package root now
  also exports the sync base client and resource classes (renamed in the
  current release); sync twins work inside a running event loop because they
  never touch one.
- Request-class limiter (D-19): `BaseApiSettings.rate_limits` declares
  requests-per-second per class (`max_requests_per_second` remains the rate of
  the `"default"` class), and `BaseApiClient.rate_class(request)` is the
  overridable hook that assigns a class per request. Each class gets its own
  minimum-interval gate; the concurrency bound is shared.
- `HeaderAuth(name, value)` for static credential headers (Crossref Plus).
- `ClientCredentialsAuth` sends a `User-Agent` on its token client
  (`user_agent=` parameter).
- `APIError.body`: the parsed JSON error payload of error responses.
- `bibliofabric.ids`: `normalize_doi`, `is_doi`, `strip_url_prefix`,
  `normalize_orcid`, `normalize_ror`, `normalize_issn`.
- `bibliofabric.paging`: `QueryDialect` and `Page[E]`.
- `QueryDialect.iterate_page_size`: the page size `iterate()` uses when the
  caller passes none.
- `ResourceClient(client, path=...)`: per-instance paths for routes bound to a
  parent id, such as `members/{id}/works`.
- Cursor iteration stops when the API returns the request cursor unchanged
  (Solr-style exhaustion).
- `SafeList` now wraps a scalar string into `[value]` instead of a character
  list.
- Default `User-Agent` built from package metadata:
  `<package>/<version> (+<homepage>; mailto:<mailto>)`.
- Debug logs redact `api_key`, token query parameters, and auth headers.
- Tooling: `uv_build` backend, `py.typed` shipped, exact `ty` pin in the `dev`
  group, ruff linting `src` and `tests`, Keep a Changelog file, and a CI
  workflow with concurrency cancellation, least-privilege permissions, and
  tag-triggered trusted publishing.

## [0.5.2]

### Fixed

- Raise `NotFoundError` for model-backed requests that receive a 404 response.
- Redact query credentials such as `api_key` from request and exception logging.
- Add opt-in validation-failure hooks carrying the raw response body or rejected
  resource record and the validation exception.
- Add `raw=True` passthrough support to `BaseApiClient.request()` and resource
  `get()`/`search()` calls.
