---
title: "Wave 1 client specs and core enablers"
---

# Wave 1 client specs and core enablers

This guide provides the starter specifications that the 11 Wave 1 client
libraries were built from, the 6 targeted `bibliofabric` core additions,
and the 2 extensions to existing clients that were planned with them.

For the step-by-step recipe to scaffold, type-check, generate sync twins, and
test any client in this repository, see
[Building a client on `bibliofabric`](../bibliofabric/writing-a-client.md).

All eleven clients are built and ship in the `bibliofabric` distribution;
they merged into it in 0.9.0 (see the
[client roster](wave-1-libraries.md)). These specs were the starting point.
Where the live API differs from a spec, the client follows the live API, and
the upstream-quirks page of the client records the difference.

## `bibliofabric` core enablers

`bibliofabric` 0.8 already provides `retry=bool`, `_fetch_batch_chunk()`,
`page_size_param: str | None`, `max_offset`, per-instance `dialect=`,
`BasicAuth`, `ClientCredentialsAuth(token_auth_method="post")`,
`RefreshTokenAuth`, automatic 401 token refresh, `_on_response()`, `stream()`,
`follow_redirects`, `connect_timeout`, and cached `TypeAdapter(list[E])`
validation.

Six lightweight, backwards-compatible core additions unlock Wave 2 without
per-client workarounds. Five of them are built, in whole or in part: the
per-client default headers of addition 1, the JSON:API unwrapper and the
`Link` header parser of addition 2, the POST search dialect of addition 3,
the XML decoder of addition 5, and five identifier normalizers from
addition 6 (ISBN, ISNI, Wikidata, GND, and VIAF). Addition 4 and the other
normalizers of addition 6 wait for a client that needs them. The
[deferred list](deferred.md#core-framework) has what is open with the reason
for each, and each addition below states its status:

1. Addition 1 adds per-client default headers: an optional
   `_default_headers: Mapping[str, str] | None` parameter (or an `Accept`
   default on `BaseApiSettings`/`BaseApiClient`) merged into owned and
   caller-supplied requests unless overridden per call. It unlocks ORCID
   (`Accept: application/vnd.orcid+json`), UKRI GtR
   (`Accept: application/vnd.rcuk.gtr.json-v7`), GLEIF
   (`Accept: application/vnd.api+json`), and DOI Content Negotiation
   (`Accept: application/vnd.citationstyles.csl+json`). This addition is
   built.
2. Addition 2 makes `ResponseUnwrapper` header-aware and adds an RFC 5988
   `Link` parser: `ResponseUnwrapper.next_cursor()` (or an optional
   companion method) reads `httpx.Headers`, and a small
   `parse_link_header()` helper ships alongside a reusable JSON:API
   unwrapper mixin (`data[].attributes` + `links.next`). It unlocks
   Software Heritage (`Link: <...>; rel="next"`), DataCite REST, OSF v2,
   Zenodo `links.next`, GLEIF LEI, and ARC NCGP. Both parts are built:
   `parse_link_header()` is exported from `bibliofabric`, and
   `Resource._next_cursor(response, body)` is the hook a resource overrides
   to read the header.
3. Addition 3 adds a POST-body search and pagination dialect:
   `Resource` subclasses declare `search_method = "POST"` with a
   `_build_search_body()` hook that places filters, page size, and
   offset/cursor in the JSON request body instead of query parameters
   (with `retry=True` for read-only search POSTs). It unlocks NIH
   RePORTER v2, Figshare `/articles/search`, ETER v4, CORE v3 POST
   search, Lens.org, and SPARQL endpoints. This addition is built as
   `Resource.search_method` with the `_build_search_body()` hook. The shared
   SPARQL sender in `bibliofabric._async.sparql` serves the POST queries of
   `bibliofabric.wikidata` and `bibliofabric.opencitations`.
4. Addition 4 adds daily quota hooks to the rate limiter. `Limiter`
   enforces explicit `(max_requests, window_seconds)` caps (fixed and
   sliding window) alongside the `req/s` spacing, plus optional daily
   budget/quota callbacks. It unlocks LoC (`20 req/min` to prevent 1h to
   72h IP bans), GLEIF (`60 req/min`), ROR (`2,000 / 5 min`), DataCite
   (`500 to 3,000 / 5 min`), ORCID (`25k to 100k / day`), and NASA ADS
   (`5,000 / day`). This addition is not built, and no client needs it yet.
5. Addition 5 adds an XML decoder next to `BaseApiClient._parse_body()`:
   `decode_xml(response)` parses an XML body into an `Element` and raises
   `APIError` the way `_parse_body()` does for malformed JSON. It unlocks
   arXiv Atom XML, PubMed `efetch`, re3data, VIAF/LoC SRU, DOI BibTeX
   ConNeg, ARK/N2T, and generic OAI-PMH harvesting. This addition is
   built. The Atom parser of `bibliofabric.arxiv` and the shared OAI-PMH
   harvester (`OaiPmhResource` in `bibliofabric._async.oai`) read XML
   through it.
6. Addition 6 expands the `bibliofabric.ids` normalizers: canonical
   normalizers and check-digit validators join the existing
   `normalize_doi`, `normalize_orcid`, `normalize_ror`, and
   `normalize_issn`:
   - `normalize_isbn` (ISBN-10 ↔ ISBN-13 + check digits)
   - `normalize_isni`, `normalize_lei`, `normalize_wikidata_qid`
   - `normalize_gnd`, `normalize_viaf`, `normalize_ark`
   - `normalize_raid`, `normalize_swhid`, `normalize_spdx`

   The ISBN, ISNI, Wikidata, GND, and VIAF normalizers are built. The LEI,
   ARK, RAiD, SWHID, and SPDX normalizers are not.

## Immediate extensions to existing clients

Before starting new packages, two high-value additions belong in existing
packages.

`bibliofabric.crossref` gains a resource client for the Crossref Data
Citation API (`/beta/datacitations/`, GA late 2026), replacing the sunset
Event Data API, and typed helpers for the Retraction Watch records embedded
in Crossref `/works` (`updated-by` / `update-type:retraction` with
`source: retraction-watch`).

`bibliofabric.openalex` documents and optionally surfaces the OpenAlex
credit/budget headers (`X-RateLimit-Credits-Used`, `cost_usd`) via
`BaseApiClient._on_response()` alongside the existing `daily_budget` 429
retry vetoing.

All three are done. The Data Citation API is still beta upstream
(`/beta/datacitations`, its own pool at 3 requests per second), so
`bibliofabric.crossref` labels `client.data_citations` as beta.

## Wave 1 candidate client starter specs

### 1. ROR v2 (organizations and funders)

The base URL is `https://api.ror.org/v2` (primary path: `organizations`).
Auth is `NoAuth()` by default, with optional `HeaderAuth("Client-Id", ...)`
for the registered 2,000 req / 5 min tier. The `QueryDialect` is
`page_param="page"`, `page_start=1`, `page_size_param=None` (fixed 20/page),
`max_page_size=20`, `default_page_size=20`, `max_offset=9980`,
`query_param="query"`, `sort_param=None`, and `select_param=None`. The
`ResponseUnwrapper` maps `results -> body["items"]`,
`total -> body["number_of_results"]`, `item -> body`, `next_cursor -> None`,
and `meta -> body["meta"]`.

There is no native multi-ID batch endpoint, so batching uses bounded
concurrent `get()` or the Zenodo dump. ROR publishes no limit for anonymous
callers and has paused registration, so the client sends no client
identification. The license is CC0 1.0 (API and Zenodo data dumps).

Upstream quirks:

- API/schema v1 was sunset in late 2025; target v2.1 fields (`names`,
  `locations`, `domains`, `external_ids` incl. `fundref`).
- Expose a dedicated `match_affiliation(affiliation: str)` method using
  `?affiliation=...` (mid-2026 default `single_search`), trusting entries with
  `chosen: true`.
- Provide an optional Zenodo JSON dump loader (~115k records) for offline
  `<1 ms` lookups and legacy Crossref Funder ID to ROR
  crosswalks (`10.13039/...`).
- The dump holds about 152,000 records. A rejected
  request (unknown filter key, page above 500, malformed `query.advanced`)
  answers HTTP 200 with an `errors` body. `query` and `query.advanced`
  cannot be combined. The keyword search does not find an ISNI, so the
  external-id lookup goes through `external_ids.all` in `query.advanced`.

### 2. ORCID API v3.0 (researchers)

The base URL is `https://pub.orcid.org/v3.0` (Public) or
`https://api.orcid.org/v3.0` (Member). Auth is `NoAuth()` for anonymous
public reads, or `ClientCredentialsAuth(client_id, client_secret, "https://orcid.org/oauth/token", scope="/read-public", token_auth_method="post")`
for Public/Member clients. The search dialect (`/expanded-search` or
`/search`) is `offset_param="start"`, `page_size_param="rows"`,
`max_page_size=200`, `default_page_size=25`, `max_offset=10_000`,
`query_param="q"`, `page_param=None`, and `sort_param=None`. Search returns
`body["expanded-result"]` (or `body["result"]`) and
`total -> body["num-found"]`; single profile sub-routes (`/{orcid}/record`,
`/works`, `/employments`, `/educations`, `/external-identifiers`) return
`item -> body`.

There is no multi-ID batch GET. The public tier allows 12 req/s (24 req/s
member), and a burst of 40/s returns `503`; daily caps are 25k/day anon,
100k/day Public Client, and unlimited Member. The license is the ORCID
Public API Terms (non-commercial restriction on the Public API); the annual
public data file is CC0. Tag accordingly in fusion policies.

Upstream quirks: the API defaults to XML, so the client sends
`Accept: application/json` on every request through the per-client default
headers (core addition 1). JSON preserves XML-derived
`{"value": "..."}` wrapper dicts throughout; normalize cleanly inside
Pydantic field validators. Normalize IDs with
`bibliofabric.ids.normalize_orcid`. `Accept: application/json` and
`application/vnd.orcid+json` both answer JSON, and `application/ld+json`
answers 406. `/expanded-search/` answers
`{"expanded-result": [...], "num-found": N}` and
`/search/` answers `{"result": [...], "num-found": N}`. `rows=1000` answers
HTTP 500, as does an unknown field name in `q`, so the client caps `rows`
at 100. `/{orcid}/biography` and `/{orcid}/emails` answer 404 with error
code 9041 when the record has none, and an activities section without
entries may answer 404 or 200 with an empty group. Every section reader maps
404 to `None`. The member API answers 403 to public API credentials, so the
client is not built for the member API and does not mint tokens. It sends
an optional `ORCID_ACCESS_TOKEN` as a bearer header. The member read routes
have the same paths as the public ones.

### 3. DataCite REST API (datasets, software, preprints and PID graph)

The base URL is `https://api.datacite.org` (paths: `dois`, `clients`,
`providers`, `prefixes`, `events`; optional GraphQL at `/graphql`). Auth is
`NoAuth()` for public read (send a descriptive `User-Agent` / `mailto` for
the identified tier), and `BasicAuth(repository_id, password)` for Member
writes/drafts. The dialect is `page_size_param="page[size]"`,
`max_page_size=1000`, `default_page_size=25`, `page_param="page[number]"`,
`max_offset=10_000`, `cursor_param="page[cursor]"`, `cursor_start="1"`,
`query_param="query"`, `sort_param="sort"`, and `select_param=None`. The
JSON:API envelope maps `results -> body["data"]`, `item -> body["data"]`,
`total -> body["meta"]["total"]`, `next_cursor ->` the `page[cursor]` query
parameter extracted from `body.get("links", {}).get("next")`, and
`meta -> body.get("meta", {})`.

Filters take one parameter per criterion, and a comma
list inside one filter means OR. The rate is 500 unid / 1,000 identified /
3,000 member per 5 min per IP, and the API sends no rate-limit headers. The
client defaults to 1.5 requests per second. The license is CC0 1.0.

Upstream quirks:

- Deep pagination past 10,000 records requires `page[cursor]=1` on the first
  request (not `*`) and following `links.next`.
- Normalize DOIs with `normalize_doi`; preserve `relatedIdentifiers` and
  `version` fields for dataset/software lineage.
- `page[size]` accepts 1 to 1000 (1001 is cut to
  1000); numbered paging stops at 10,000 records with a 400; a cursor walk
  always orders by `created` ascending, whatever `sort` says; `sort`
  accepts `relevance`, `name`, `created`, `updated`, `published`,
  `view-count`, `download-count`, `citation-count`, and `title` (a `-`
  prefix reverses it); date filters take years; `fields[dois]` silently
  drops `resourceTypeGeneral`. `/dois/{id}/media`, `/views`, `/downloads`,
  and `/url` answer 404 without a login, and `/prefixes/totals` answers
  204.

### 4. Semantic Scholar (graph, bulk search and batch)

The base URL is `https://api.semanticscholar.org/graph/v1` (plus optional
`/recommendations/v1`, `/datasets/v1`). Auth is
`HeaderAuth("x-api-key", api_key)`, strongly recommended (the anonymous
pool suffers frequent `429` throttling).

The standard search dialect (`/paper/search`) is `offset_param="offset"`,
`page_size_param="limit"`, `max_page_size=100`, `default_page_size=25`,
`max_offset=1_000`, `query_param="query"`, `select_param="fields"`,
`page_param=None`, and `sort_param=None`. The bulk search dialect
(`/paper/search/bulk`, via per-instance `dialect=`) is
`cursor_param="token"`, `cursor_start=None`, `page_size_param=None` (fixed
1,000/page), `query_param="query"`, `select_param="fields"`, and
`sort_param="sort"`. The `ResponseUnwrapper` maps `results -> body["data"]`,
`item -> body`, `total -> body.get("total")`,
`next_cursor -> body.get("token")`, and `meta ->` the remaining keys.

Batching overrides `_fetch_batch_chunk()` to call `POST /paper/batch` (up
to 500 IDs per chunk, `json={"ids": chunk}`, `params={"fields": ...}`,
`retry=True`) and `POST /author/batch`. An intro API key allows 1 req/s
(`max_requests_per_second=1.0`). The license is ODC-By 1.0
(datasets/corpus) and the AI2 API License (attribution required; SPECTER2
embeddings Apache 2.0).

Upstream quirks: the API accepts prefixed IDs (`DOI:...`, `ARXIV:...`,
`PMID:...`, `CorpusId:...`, or a bare 40-char S2 paper ID); preserve the
prefix during `_normalize_id()` and match it back in `_record_keys()`.
`POST /paper/batch` returns `null` entries in the JSON array for missing
IDs, so filter `None` items inside `_fetch_batch_chunk()`. Always specify
`select=` (`fields=`) explicitly; the default response is minimal
(`paperId`, `title`). A key without full access answers HTTP 403, and the
client works without a key. Without a key, `/paper/search`,
`/paper/search/match`, `/snippet/search`, the `URL:` and
`PubMedCentral:` id forms, and the patent search routes answer 429,
because the shared pool is contended. The client wraps them from the
published specification, and the docs page lists them as unverified.
`POST /paper/batch` and `POST /author/batch` take a bare JSON array of ids
and answer a bare array with `null` in the place of an unknown id.
`fields` is a query parameter on both. The client sends at most 500 ids
per paper call and 1000 ids per author call.
`fields=openAccessDoi` and `fields=embedding` answer 400 without a key,
and a dataset file listing answers 401 without a key.
`/paper/autocomplete` answers `{"matches": [...]}`, and
`GET /dataset/releases` answers a plain array of release ids. The
published limits are 1000 requests per second for the
shared anonymous pool and 1 request per second for an introductory key.
The pool is contended, so the client defaults to 1 request per second and
concurrency 1.

### 5. DOAJ API v4 (gold and diamond OA journals)

The base URL is `https://doaj.org/api/v4` (paths: `search/journals/{query}`,
`search/articles/{query}`, `journals/{id}`, `articles/{id}`;
`journals` and `articles` have no list route). Auth is
`NoAuth()` for public read/search. The dialect is `page_param="page"`,
`page_start=1`, `page_size_param="pageSize"`, `max_page_size=50`,
`default_page_size=10`, `sort_param="sort"`, and `query_param=None` (the
search query is embedded in the path). The `ResponseUnwrapper` maps
`results -> body["results"]`, `item -> body`, `total -> body.get("total")`,
`next_cursor -> None`, and `meta ->` the envelope minus `results`.

Batching of ISSN lookups goes through a Lucene `OR` query
(`issn:1234-5678 OR issn:8765-4321`) in `/search/journals/{query}`. The
documentation states a limit of about 2 requests per second, and the client
defaults to 1 request per second to share the quota. The API cuts
`pageSize` above 50 to 50, and the default is 10. The license is CC0 1.0.

Upstream quirks: API v1 to v3 are deprecated, so the client always targets
`/api/v4/`. Search encodes the Lucene query as a URL-encoded path segment
(`/search/journals/{query}`); handle it via a resource method or a
path-building override. Capture `bibjson.apc`, `bibjson.license`,
`bibjson.preservation`, `bibjson.editorial.review_process`, and
`bibjson.seal` for canonical Venue records.
`/api/search/...` and `/api/v4/search/...` answer the same envelope, and
the client wraps v4. The API answers 400 beyond the
first 1000 records of a query, because `(page - 1) * pageSize + pageSize`
must be at most 1000, and `page=0` is treated as page 1. Wildcards answer
400. `AND`, `OR`, `ANDNOT`, quoted phrases,
and ranges work. A license filter needs the stored spelling, such as
`license:"CC BY"`. An unknown DOI answers 200 with
`total` of 0, and the client raises `NotFoundError` on an empty envelope.
The documentation states a limit of 2 requests per
second with bursts of five, and the client defaults to 1 request per
second. `GET /api/journals/{id}` and
`GET /api/articles/{id}` answer 200 without a key for a DOAJ record id,
with more fields than a search result (`es_type`, `last_manual_update`,
and a fuller `admin` section).

### 6. OpenCitations (Index v2 + Meta v1)

The base URLs are `https://api.opencitations.net/index/v2` and
`https://api.opencitations.net/meta/v1`. Auth is `NoAuth()`. The optional
OpenCitations Access Token is not in the client yet (see the
[deferred list](deferred.md)). The dialect is unpaged, with
`page_size_param=None`, `page_param=None`, `offset_param=None`,
`cursor_param=None`, `sort_param=None`, `query_param=None`, and
`select_param=None`. The endpoints return a top-level JSON `list[dict]`, so
the `ResponseUnwrapper` maps `results -> body`, `item -> body[0]` (raising
`NotFoundError` when empty), `total -> len(body)`, `next_cursor -> None`,
and `meta -> {}`.

The Meta API accepts `__`-delimited ids
(`/metadata/doi:a__doi:b`, one row per id), and the Index API answers `[]`
for a multi-id path, so it takes one id per request. The documented rate is
180 req/min/IP, and the client defaults to 3 requests per second. The
license is CC0 1.0.

Upstream quirks:

- Legacy `COCI`, `POCI`, and `/index/v1` are deprecated/archived; target only
  `/index/v2` and `/meta/v1`.
- Missing IDs return HTTP `200` with an empty JSON list `[]` rather than
  `404`; map empty responses cleanly in `get()` / `unwrapper.item()`.
- Index v2 exposes `oci`, `citing`, `cited`, `creation`, `timespan`,
  `journal_sc`, and `author_sc` (self-citation flags).
- Index v2 has six operations (`/citation/{oci}`,
  `/citations/{id}`, `/references/{id}`, `/citation-count/{id}`,
  `/reference-count/{id}`, `/venue-citation-count/{issn}`), and Meta v1
  has three (`/metadata/{ids}`, `/author/{id}`, `/editor/{id}`). The rows
  accept `require`, `filter`, `sort`, and `format=csv` (the `Accept`
  header alone does not switch the format). Counts arrive as strings.

### 7. Europe PMC (articles, preprints, citations and annotations)

The base URL is `https://www.ebi.ac.uk/europepmc/webservices/rest` (plus
`https://www.ebi.ac.uk/europepmc/annotations_api`). Auth is `NoAuth()`.
The search dialect (`/search`) is `cursor_param="cursorMark"`,
`cursor_start="*"`, `page_size_param="pageSize"`, `max_page_size=1000`,
`default_page_size=25`, `iterate_page_size=1000`, `query_param="query"`,
`sort_param="sort"`, `page_param=None`, and `select_param=None` (use
`resultType="core"` or `"lite"`). The `ResponseUnwrapper` maps
`results -> body["resultList"]["result"]`, `total -> body["hitCount"]`,
`next_cursor -> body.get("nextCursorMark")`, and `meta ->` `request` and
`version`.

Batching of PMIDs/DOIs goes through a Lucene `OR` query
(`EXT_ID:12345 OR EXT_ID:67890`) in `/search`; the annotations API batches
1 to 8 article IDs per request. There is no hard key cap; the polite pacing
is ~5 to 10 req/s. The license is open metadata; full-text reuse is
governed by the explicit per-article CC license field.

Upstream quirks: always pass `format=json` (XML is the default otherwise!).
`cursorMark` echoes the current cursor when exhausted, and
`Resource._iterate_cursor()` already handles that automatically.
Pass `resultType="core"` to retrieve full abstracts, grants, MeSH headings,
and full-text URLs (`lite` omits them). `pageSize`
accepts at most 1000, and a larger value answers 404. `nextCursorMark`
repeats unchanged when the list is exhausted. A search can take about ten
seconds and answers transient 503 errors, which the client retries.
The data links route is `/{source}/{id}/datalinks` in
lower case, and `dataLinks` answers 404. The routes `comments`,
`correctionsAndErratum`, and `textMinedTerms` answer 404 and are absent
from the OpenAPI document. Comments and corrections are part of the core
record, and text-mined terms moved to the annotations API.
`fullTextXML` and `supplementaryFiles` take a bare id such as
`PMC13810549`. They answer 406 to `Accept: application/json` and need
`application/xml`. `bookXML` answers 200 with a message element for a book
without open access XML. The grants API is the Grist
API at `https://www.ebi.ac.uk/europepmc/GristAPI/rest/get/query=<q>&format=json&page=N`.
The parameters must follow `&` and not `?`, because `?` makes the route
answer 406 to a JSON `Accept` header. `HitCount` is a JSON string.
The annotations API has five routes. Four of them
page with a float `cursorMark` and signal exhaustion with a
`nextCursorMark` of `-1.0`. `annotationsBySectionAndOrType` without a
filter returns about 24 MB.

### 8. Zenodo / InvenioRDM (datasets and software releases)

The base URL is `https://zenodo.org/api` (generalizable to any InvenioRDM
instance by swapping `base_url`). Auth is `NoAuth()` for public read (a
`User-Agent` is mandatory, otherwise `403`), with optional
`StaticTokenAuth(token)` for a higher page size (`100` vs `25`) and
private/deposit access. The dialect comes from per-instance `dialect=`
based on auth presence: `page_param="page"`, `page_start=1`,
`page_size_param="size"`, `max_page_size=25` (unauth) or `100` (auth),
`default_page_size=25`, and `page * size` at most 10,000 (Elasticsearch
`max_result_window`), with `query_param="q"` and
`sort_param="sort"`. The `ResponseUnwrapper` maps
`results -> body["hits"]["hits"]`, `item -> body`,
`total -> body["hits"]["total"]`, `next_cursor -> None` (or `links.next`),
and `meta -> {"aggregations": body.get("aggregations", {})}`.

Batching of concept/version DOIs uses an `OR` clause in `q`, which uses the
Elasticsearch query-string syntax. The search pace meets no limit, and the
API sends no rate-limit headers. The
client defaults to 2 requests per second. The license is CC0 for metadata,
and record files follow their declared SPDX license (default CC-BY 4.0).

Upstream quirks:

- Always distinguish `conceptdoi` (all versions) vs. `doi` (specific version)
  and preserve `files[].checksum` (`md5:...`).
- Use `BaseApiClient.stream()` for downloading dataset/software archives so
  auth, throttling, and typed errors apply automatically.
- The API serves the legacy record schema
  (`recid`, `conceptrecid`, `metadata`), not the InvenioRDM schema that
  the documentation describes. A concept id answers 302 to the newest
  version, `mostrecent` orders by last update, and `all_versions=true`
  returns every version instead of one record per concept.
- `/api/vocabularies/{vocabulary}` serves the
  `resourcetypes`, `licenses`, `languages`, `communitytypes`, `funders`,
  and `affiliations` vocabularies in a hits envelope;
  `/api/communities/{id}/subcommunities` answers the RDM-shaped hits
  envelope; and `https://zenodo.org/oai2d` answers all six OAI-PMH verbs
  (a `ListRecords` call without a match answers 422 with
  `noRecordsMatch`).

### 9. DOI RA / content negotiation + ISSN Portal ConNeg

Two small lookup clients: `bibliofabric.doi` for the DOI proxy at doi.org and
`bibliofabric.issn` for the ISSN Portal.

The DOI proxy serves three routes. `https://doi.org/ra/{doi1},{doi2}` is
the batch DOI Registration Agency lookup (returns a JSON list of
`{"DOI": ..., "RA": "Crossref" | "DataCite" | ...}`).
`https://doi.org/api/handles/{doi}` returns the raw Handle.net JSON record.
`https://doi.org/{doi}` is HTTP Content Negotiation with
`follow_redirects=True` and `Accept: application/vnd.citationstyles.csl+json`
(or `application/vnd.schemaorg.ld+json`, `application/x-bibtex`).
Crossref answers CSL JSON, Unixref XML, BibTeX, and
RIS, and answers 406 for schema.org JSON-LD and DataCite JSON; DataCite
answers all of them; mEDRA answers CSL JSON, BibTeX, and RIS. The client
keeps the catalog in `bibliofabric.doi.media_types`. The ISSN Portal serves
JSON-LD at `https://portal.issn.org/resource/ISSN/{issn}` with
`Accept: application/ld+json`. Without that `Accept`
header, `?format=json` answers with HTML, and the JSON-LD is a single node.

Auth is `NoAuth()`. `/ra/{doi1},{doi2}` accepted a list of 200 DOIs and
answered 414 for 500, so the client chunks at 100.
`/doiRA/` serves the same route. doi.org publishes no limit; the client
defaults to 2 requests per second. ISSN Portal free ConNeg is individual
lookup only (polite pacing, aggressive local caching). The license is open
resolution infrastructure; the individual DOI metadata license follows its
Registration Agency, and ISSN Portal free ConNeg is non-bulk.

Upstream quirks:

- doi.org redirects content negotiation to the data server of the
  registration agency (Crossref `api.crossref.org/v1/works/{doi}/transform`,
  DataCite `data.crosscite.org/{doi}`). The `Accept` header survives the
  redirect. The client follows redirects on the content request only, so
  that a caller can still read the 302.
- Without an `Accept` header the proxy redirects to
  the landing page; `HEAD` answers 302 with the same `Location`; the
  Handle REST API accepts `index`, `type`, `auth`, and `recursive`; the
  old Handbook URL for resolution now redirects to a landing page, and
  the current reference is the DOI resolution documentation that the
  package cites.
- The ISSN Portal JSON-LD is one node per resource,
  not a `@graph` array as this spec assumed.
- The ISSN Portal answers JSON-LD for
  `/resource/ISSN/{issn}` and `/resource/ISSN-L/{issn}` only. The free
  search (`/search`) and the Title Word Abbreviation list (`/ltwa`) are
  HTML pages, which the client reads with the standard library parser.
  The portal has no SPARQL endpoint. The SRU Search API, OAI-PMH access,
  and the ISSN-H families need a paid subscription.

### 10. Wikidata (universal PID crosswalk hub)

The base URLs are `https://www.wikidata.org/w/rest.php/wikibase/v1` (REST
API v1), `https://www.wikidata.org/w/api.php` (Action API, batch), and the
optional SPARQL endpoint `https://query.wikidata.org/sparql`. Auth is
`NoAuth()` (optional OAuth2). A descriptive `User-Agent` with a contact
URL/email is strictly mandatory (`BaseApiSettings.mailto` handles this
cleanly; generic user agents receive immediate `429`). The Action
`wbsearchentities` dialect is `offset_param="continue"`,
`page_size_param="limit"`, `max_page_size=50`, `default_page_size=25`,
`query_param="search"`, `page_param=None`, and `sort_param=None`. Action
`wbgetentities` returns a dict keyed by QID (`body["entities"]`); convert
`list(body["entities"].values())` (filtering `"missing" in item`) in
`results()`.

Batching overrides `_fetch_batch_chunk()` to call Action `wbgetentities`
with `ids=Q1|Q2|...` (up to 50 QIDs per request). Honor `Retry-After`;
keep SPARQL queries under the 60s timeout and ≤5 concurrent. The license
is CC0 1.0.

Upstream quirks:

- Extract external IDs from well-known properties (`P496` ORCID, `P6782` ROR,
  `P213` ISNI, `P214` VIAF, `P227` GND, `P244` LCCN, `P269` IdRef, `P1278`
  LEI, `P236` ISSN, `P356` DOI, `P6179` / `P10283` OpenAlex).
- Cache entity responses aggressively with `ETag` / `If-None-Match` when
  revalidating crosswalks.
- The Action API answers every error
  with HTTP 200 and an `error` object, and `wbgetentities` takes at most
  50 ids. `wbsearchentities` reports no total. `Special:EntityData/{id}.{format}`
  serves one entity as `json`, `jsonld`, `rdf`, `nt`, `ttl`, or `n3`, and
  `https://www.wikidata.org/entity/{id}` redirects to it. The REST API
  adds `/search/*`, `/suggest/*`, and `/statements/*`. The lexeme routes
  live under `/w/rest.php/wikibaselexeme/v0`, and the linked-data endpoint
  of the query service is gone. The client wraps all of these read routes.
