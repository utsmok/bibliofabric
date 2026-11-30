---
title: "Deferred work"
---

# Deferred work

This page lists everything that the clients left out, with the reason and the condition that unblocks it. An item leaves this page only when it is done.

## Out of scope: write routes

Write routes of every API are out of scope permanently. The clients cover
public read endpoints only, and this page lists no write routes.

## Decisions not yet made

These items wait for a maintainer decision, not for an upstream event.

| Item | What the decision covers |
|---|---|
| Typed Zenodo facet aggregations | Which facets need typed models. Search answers `aggregations` with a different bucket shape per facet, and the client returns them as plain dicts in `Page.meta`, so no data is lost. |
| Typed models for OAI-PMH metadata schemas | Which metadata prefixes need typed models. The metadata element depends on the prefix, and each Zenodo OAI-PMH record carries the metadata as raw XML. |
| Handle `callback` and `recursive` parameters | Whether `bibliofabric.doi` exposes them. `callback` asks for a JSONP body, which no Python client needs, and `recursive` is not in the factsheet and changed no answer in the proxy. |
| rxiv JATS download | Whether `bibliofabric.rxiv` wraps the per-version `jatsxml` download. It is a download per preprint, not an API route, and `Preprint.jatsxml` holds the URL. |
| Typed JATS models for Europe PMC | Which JATS elements need models. The XML routes return the document as text in `XmlDocument`. |

## Dump loaders

The project ships a loader for every dump in the end, with one split. A
loader is in scope for the current waves when a real file of the dump is
small enough to keep as a test fixture, so a test reads the real file. A
loader that only works on a full-corpus file waits for a later optional
wave. Four loaders wait there: the OpenCitations database dumps, the ORCID
public data file, the Europe PMC full-text corpus and supplementary files,
and the arXiv request-pays S3 buckets.

No shipped loader passes that bar today, so none is an example. The ROR dump
loader (`bibliofabric.ror.iter_dump_records()`) streams real dump zips in
production, but its tests build small synthetic zips. `journals.download_csv()`
of `bibliofabric.doaj` downloads the real public journal CSV export, but its
tests mock the download and read synthetic CSV text. Neither test reads a
real file of its dump.

## Core framework

The shipped part of the six planned core additions covers per-client default
headers (`BaseApiClient._default_headers` sends per-client headers such as
an `Accept` type), the JSON:API unwrapper (`JsonApiUnwrapper` reads JSON:API
envelopes), and the `bibliofabric.ids` normalizers for ISBN, ISNI, Wikidata,
GND, and VIAF. The rest stays open.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| RFC 5988 `Link` header parser for paging | No Wave 1 read route pages through headers only. DOAJ and Zenodo carry their page links in the response body. | A Wave 2 client that pages through headers, such as Software Heritage, OSF, or GLEIF. |
| POST-body search dialect | The trigger has fired: `bibliofabric.wikidata` and `bibliofabric.opencitations` send SPARQL queries by `POST` today, with the request handling local to each client. `bibliofabric` still has no shared `POST` search dialect, so every POST-only API would repeat that handling. | Nothing external. The trigger has fired, and this is the next core work item. A shared dialect (request body document, content type, paging of `POST` responses) would serve `bibliofabric.wikidata`, `bibliofabric.opencitations`, and APIs such as NIH RePORTER, Figshare, or CORE. |
| Window limiter and daily quota hooks | No Wave 1 API enforces a window or daily quota that the per-second limiter cannot respect. | LoC, GLEIF, or NASA ADS, which ban or throttle by minute or by day. |
| Pluggable non-JSON decoder | The trigger has fired: `bibliofabric.arxiv` ships its own Atom parser (`packages/bibliofabric/src/bibliofabric/arxiv/atom.py`) and other clients parse XML or text locally. `bibliofabric` still has no decoder extension point on the shared client. | Nothing external. `bibliofabric.arxiv` already needs the hook, and later PubMed `efetch`, SRU, or a generic OAI-PMH harvester would plug into it. |
| Identifier normalizers for LEI, ARK, RAiD, SWHID, and SPDX | No Wave 1 payload carries these identifiers as first-class fields. | GLEIF LEI, arXiv, DataCite (RAiD), or Software Heritage clients. |

## ROR (`bibliofabric.ror`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Client identification | ROR paused registration for client ids and enforces no client-id limit until it reopens. The documented tiers once registration resumes are 2,000 requests per 5 minutes with a `Client-Id` header and 50 without; the client sends no `Client-Id` header and paces itself to 6 requests per second. | ROR reopening registration. The client id then goes into `_default_headers`. |
| Complete lists through the API | The API reaches at most 10,000 records per query and cannot OR two different filter keys. This is an upstream limit. | Nothing on our side. Use the data dumps, which the client reads. |
| Searching external ids that contain a quote, a backslash, or a colon | The query parser of ROR rejects such values. | An upstream change. Pass bare ids. |

## Zenodo (`bibliofabric.zenodo`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Live check of the token settings | The `Authorization` header and the page size of 100 with a token are covered by offline tests only. | A Zenodo access token. |
| `GET /api/records/{id}/files-archive` (every file of a record as one zip) and `GET /api/names` | Both answer 403 without a token. `download_file()` fetches each file of a record. | A Zenodo access token. |

## DataCite (`bibliofabric.datacite`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Read routes `media`, `url`, `views`, and `downloads` under `/dois/{id}` | They answer 404 without a login. | A DataCite account, whose credentials the client then sends. |
| Usage Reports API and API-key management | Both need a login. | A DataCite account. |

## OpenCitations (`bibliofabric.opencitations`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Access Token in the `authorization` header | Both APIs answer without a token. The token is free, counts unique users, and does not change the limit. A caller can send one through a prepared `httpx.AsyncClient`, which an offline test covers. | A token from OpenCitations, then an optional setting in the client. |
| `json=array(...)` and `json=dict(...)` row transformations | The plain rows carry every field. These parameters only reshape a row. | A caller that needs the reshaped rows. |
| Legacy Index API v1 (`/index/v1/...`) | It is the predecessor of v2. Its rows carry bare DOIs and a subset of the v2 fields, and it still answers 200. | A caller that needs a field only v1 returns. |
| OCI Resolver (`oci.opencitations.net`) | It is a web page that returns information about one citation for any OCI. `index.citation()` covers the citations of the Index. | A caller that must resolve the OCIs of other datasets. |

## DOI (`bibliofabric.doi`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Resolver parameters `noredirect`, `urlappend`, `locatt`, `ignore_aliases`, and `nols` | `noredirect` answers an HTML page, not an API. The other four reshape the redirect for multiple-resolution links. `locations()` lists the redirect targets, and `handle()` returns the record that holds them. | A caller that needs the reshaped redirect. |
| `?pretty=true` on `/ra/` and on the Handle API | It only indents the JSON. | A caller that reads the raw JSON text. |
| Content negotiation for EIDR, JaLC, and OP | These agencies answer `/ra/`, but no sample DOI was exercised, so `AGENCY_SUPPORT` does not list them. | Sample DOIs from those agencies. |

## Semantic Scholar (`bibliofabric.semanticscholar`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Live check of the keyed paths | The keyed routes were wrapped from the published specification, and keys without full access answer HTTP 403. | A working key, then one live run with `SEMANTICSCHOLAR_API_KEY` set. |
| Live check of `/paper/search`, `/snippet/search`, and the `URL:` id form | The anonymous pool answers 429 for these three. The client wraps them from the published specification, and the docs page lists them as unverified. `/paper/search/match`, `/paper/autocomplete`, `/patent/search`, the recommendations, and the release listing passed live checks without a key. | A key, or a quiet hour on the anonymous pool. |
| Dataset file downloads and diffs | The file listing answers 401 without a key. A download is a plain HTTP GET of a pre-signed URL. | A key. |
| Live check of the paper fields `openAccessDoi` and `embedding` and the author fields `normalizedAffiliations` and `aliases` | They answer 400 without a key. The models carry the fields. | A key with access to those fields. |

## ORCID (`bibliofabric.orcid`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Member API on `api.orcid.org` | The member API answers 403 to public API credentials. The member read routes have the same paths as the public ones. | ORCID member credentials. |
| `application/ld+json` representations | The API answers 406 for that media type. | The API serving JSON-LD. |
| The `/{orcid}/invited-to-peer-review` route | The public API answers 404 for it. The activities summary lists peer reviews under `peer-reviews`, which the client wraps. | ORCID serving the route on the public API. |

## Europe PMC (`bibliofabric.europepmc`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `format=xml` and `format=dc` on the search, and `format=xml` on the per-article routes | The client requests `format=json`. The other formats return the same records in XML or Dublin Core. | A caller that needs those formats, then typed wrappers for them. |
| The `/preprint/{source}/{id}` routes of older documentation | The service answers 404 for all of them. A preprint record is available through `/article/PPR/{id}` and the `SRC:PPR` search, which the client wraps. | The service adding the routes. |

## Wikidata (`bibliofabric.wikidata`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Batches above 50 ids on `wbgetentities` | The API answers `toomanyvalues` above 50 ids, and the client chunks at 50. | The higher limit needs an approved bot flag. |
| Several entities per `Special:EntityData` request | The route serves one entity per request. | The service adding a multi-id JSON route. |
| Per-form and per-sense REST routes | The lexeme REST API has no route for a single form or sense. The lexeme payload carries its forms and senses. | The lexeme REST API adding the routes. |
| SPARQL UPDATE | The query service is read-only. | Nothing on our side. The service has no update endpoint. |
| Linked-data endpoint of the query service (`/bigdata/ld/...`) | The endpoint is gone (404). | Nothing on our side. |
| Wikibase submodules of the MediaWiki query API (`meta=wbcontentlanguages`, `list=wblistentityusage`, `prop=wbentityusage`, `list=wbsubscribers`, `prop=pageterms`, `list=wbsearch`) | They describe wiki pages and the use of entities on other wikis, not the entities themselves, and `list=wbsearch` repeats `wbsearchentities`. `client.request("GET", "w/api.php", params=...)` reaches them today. | A caller that needs typed results for one of them. |

## DOAJ (`bibliofabric.doaj`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Applications search (`GET /api/v4/search/applications/{query}`) | The route answers 401 without an admin key. | A DOAJ admin key. |
| Download of the full journal and article data dumps | DOAJ grants access to the dumps case by case, and the dump routes answer 401 without it. The public journal CSV export is wrapped by `journals.download_csv()`. | An access grant from DOAJ, then a dump loader like the ROR one. |

## ISSN Portal (`bibliofabric.issn`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| SRU Search API | It is a paid service. `/sru` answers 404 without an account. | A subscription and its API key. |
| OAI-PMH access | It is a paid service. `/oai` and `oai.issn.org` answer 404 without an account. | A subscription. |
| ISSN-H families (`/resource/ISSN-H/{issn}`) | The page says they are reserved to subscribers. | A subscription. |
| `/ltwa-export` CSV export | The route answers 502 with the page parameters. The HTML table is wrapped. | The portal serving the export again. |
| Search export and browse (`/internal/search/export`, `/internal/browse`) | Both answer 404 without a session. | A full-access account. |
| ROAD record views and `publishers.issn.org` | They answer HTML only and add no machine-readable read route. | The ISSN Centre publishing machine-readable answers for them. |

## arXiv (`bibliofabric.arxiv`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| OAI-PMH interface (`https://oaipmh.arxiv.org/oai`, formats `arXiv`, `arXivRaw`, and `oai_dc`) | It is the bulk harvest route and answers XML with resumption tokens. The roadmap plans one shared OAI-PMH harvester in `bibliofabric` for arXiv, EarthArXiv, and repositories; `bibliofabric.zenodo` has its own OAI-PMH client today. | The shared harvester, then an `oai` resource on `bibliofabric.arxiv`. |
| RSS and Atom announcement feeds (`https://rss.arxiv.org/rss/{category}`) | They list the daily announcements, which the query API returns too with `sortBy=submittedDate`. | A caller that needs the announcement order of one day. |
| Bulk data on Amazon S3 (PDF and source tarballs) | The buckets are requester-pays and need AWS credentials. | An AWS account; the loader decision sits in [Dump loaders](#dump-loaders). |

## bioRxiv and medRxiv (`bibliofabric.rxiv`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The XML (OAI-PMH style) and HTML formats of `details` and `funder`, and the CSV downloads of `pub`, `sum`, and `usage` | They carry the same records as the JSON format the client reads. | A caller that needs one of these formats. |
| The reports pages (`https://api.biorxiv.org/reports`) | They are HTML pages for people. | A machine-readable form of the reports. |
