---
title: "Deferred work"
---

# Deferred work

This page lists everything that the clients left out, with the reason and the condition that unblocks it. An item leaves this page only when it is done.

## Out of scope: write routes

Write routes of every API are out of scope permanently. The clients cover
public read endpoints only, and this page lists no write routes.

## Dump loaders

The project ships a loader for every dump in the end, with one split. A
loader is in scope for the current waves when a real file of the dump is
small enough to keep as a test fixture, so a test reads the real file. A
loader that only works on a full-corpus file waits for a later optional
wave. Four loaders wait there: the OpenCitations database dumps, the ORCID
public data file, the Europe PMC full-text corpus and supplementary files,
and the arXiv request-pays S3 buckets.

Six loaders ship under this rule. `download_csv()` of `bibliofabric.hkdir`
streams each whole DBH table, and its test reads a verbatim table 850
download kept as the fixture. `client.exports` of `bibliofabric.nsfawards`
reads the fiscal-year export zips, and its test reads a real 1960 zip of
5 KB. `iter_resolver_dataset()` of `bibliofabric.identifiersdotorg` reads
the resolver dataset snapshot, and its test reads a trimmed slice of the
real snapshot kept as the fixture. `iter_dump_records()` of
`bibliofabric.jufo` reads the nightly `massa.json.zip` full corpus, and its
test reads the first 200 records of a real nightly kept as the fixture.
`iter_dump_records()` of `bibliofabric.ror` reads the Zenodo data dump, and
its test reads the first 50 records of a real 2026-11-19 dump zip kept as
the fixture, with the real member layout of a JSON record member beside a
CSV flat-file member; the other ROR tests keep synthetic zips for the
malformed shapes a real file never produces. `journals.download_csv()` of
`bibliofabric.doaj` downloads the real public journal CSV export, and its
test serves the header row and the first 40 rows of a real download kept
as the fixture; the transport tests keep synthetic bodies for error
responses the real export does not produce.

## Core framework

All six planned core additions ship: per-client default
headers (`BaseApiClient._default_headers` sends per-client headers such as
an `Accept` type), the JSON:API unwrapper (`JsonApiUnwrapper` reads JSON:API
envelopes), the RFC 5988 `Link` parser (`parse_link_header` and the
`Resource._next_cursor` hook), the POST search dialect
(`Resource.search_method`), the XML decoder (`decode_xml`), and the
`bibliofabric.ids` normalizers for ARK, SWHID, SPDX, LEI, RAiD, ISBN, ISNI,
Wikidata, GND, and VIAF. The shared SPARQL sender (`bibliofabric._async.sparql`) and the
shared OAI-PMH harvester (`OaiPmhResource` in `bibliofabric._async.oai`) are
built too. The rest stays open.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Typed models for OAI-PMH metadata schemas other than `oai_dc` and `oai_cerif_openaire` | The metadata element depends on the prefix. `oai_dc` ships typed as `OaiRecord.dublin_core`, and `oai_cerif_openaire` ships typed as `OaiRecord.cerif` (the five CERIF entity models; other entity types answer `None`). The remaining prefixes stay raw XML in `OaiRecord.metadata`. | A caller that needs a typed model for another prefix. |

## Gated sources

These sources have no client because access depends on an approval that
the project cannot get for every user.

| Source | Why it is deferred | Unblocked by |
|---|---|---|
| Keepers Registry (`keepers.issn.org`) | There is no public API: `/api` answers 404, and the ISSN Centre sells API access. The DOAJ `preservation` object, the Portico holdings workbook (`https://api.portico.org/holdings/e-journals.xlsx`), and the `recordKeepers` variable of ISSN Portal record pages carry preservation status for free. | A public Keepers API. |
| Lens.org scholarly and patent API | Access needs a Lens member plan or an approved trial. | A user who brings an approved token and asks for a client. |
| Dimensions DSL API | Access needs an institutional licence or an approved free scientometric research grant. | A user who brings an approved key and asks for a client. |

## OpenAlex (`bibliofabric.openalex`)

The client covers the eleven read surfaces of the API: works, authors,
sources, institutions, topics, keywords, publishers, funders, awards,
locations, and links.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Typed filter fields beyond the common set | The filter models carry the fields callers need most; `extra="allow"` passes every other filter upstream unchanged, so a new or renamed filter still works. | A request for typed fields on one filter. |
| The deprecated and paid filter fields | OpenAlex deprecates them or reserves them for the paid tier; raw `params=` passes them for a caller that holds the access. | A caller that holds paid access and names the field. |
| By-id calls on links (`get()`, `exists()`, `batch_get()`, `group_by()`, `iterate_group_by()`, `sample()`) | A link record carries no id, so the by-id calls have nothing to address; `search()` and `iterate()` read the route and require an `origin` or `target` filter. | Nothing; the route serves no id field. |
| `resolve_references` (match confidence for up to 25 citations) | It exists only as a tool on the official MCP server at `https://mcp.openalex.org/mcp`, which needs OAuth; `https://api.openalex.org/resolve_references` answers 404. `bibliofabric.references.check_references` covers the same job with REST search. | A public REST route for it. |

## OpenAIRE (`bibliofabric.openaire`)

The client covers the Graph API v4 entities, the relations route over the
links endpoint, and Scholexplorer V3.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `get()`, `exists()`, and `batch_get()` on links | A relation record carries no id, so the by-id calls have nothing to address; `relations()` and `iterate_relations()` read the route. | Nothing; the route serves no id field. |
| The Scholexplorer V2 host beyond link-provider queries | V3 is the current Scholix version; the client reaches V2 only because V3 silently ignores `linkProvider`. | Upstream honoring `linkProvider` in V3. |

## Crossref (`bibliofabric.crossref`)

The client covers the works, journals, funders, members, types, prefixes,
and licenses routes and the beta Data Citations API.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| A live pass over a Metadata Plus pool | The offline suite covers Plus auth with fixtures; no live call has exercised a Plus pool or its rate classes. | A Plus token, then a run of the example scripts against it. |
| A list route for prefixes | Upstream serves no prefix list; `search()`, `count()`, `iterate()`, and `batch_get()` raise `ConfigurationError`, and `get()` fetches one prefix by id. | An upstream list route. |
| `get()`, `exists()`, `agency()`, and `latest_version()` on scoped works views | The scoped `/{parent}/{id}/works` route answers a list, not a record; `parent.works(id)` addresses one work. | Nothing; the route has no by-id form. |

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
| Typed facet models | Search answers `aggregations` with a different bucket shape per facet, and the client returns them as plain dicts in `Page.meta`, so no data is lost. | A request for typed facets. |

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
| The `callback` and `recursive` parameters | `callback` asks for a JSONP body, which no Python client needs, and `recursive` is not in the factsheet and changed no answer in the proxy. | Nothing on our side. |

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
| Typed JATS models | JATS is large, and the XML routes already return the document as text in `XmlDocument`. | A caller that needs typed JATS elements. |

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
| RSS and Atom announcement feeds (`https://rss.arxiv.org/rss/{category}`) | They list the daily announcements, which the query API returns too with `sortBy=submittedDate`. | A caller that needs the announcement order of one day. |
| Bulk data on Amazon S3 (PDF and source tarballs) | The buckets are requester-pays and need AWS credentials. | An AWS account; the loader decision sits in [Dump loaders](#dump-loaders). |

## bioRxiv and medRxiv (`bibliofabric.rxiv`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The XML (OAI-PMH style) and HTML formats of `details` and `funder`, and the CSV downloads of `pub`, `sum`, and `usage` | They carry the same records as the JSON format the client reads. | A caller that needs one of these formats. |
| The reports pages (`https://api.biorxiv.org/reports`) | They are HTML pages for people. | A machine-readable form of the reports. |

## ClinicalTrials.gov (`bibliofabric.clinicaltrials`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `format=csv`, `json.zip`, `fhir.json`, and `ris` on `GET /studies/{nctId}` | They render the record that `get()` already returns as JSON, and FHIR and RIS are untyped conversion outputs. | A caller that needs one of the other renderings, then a typed wrapper for it. |
| A `markupFormat` keyword | The parameter only switches the legacy markup of historical records, and `params={"markupFormat": "legacy"}` sends it today. | A caller that needs it as a typed keyword. |
| The data archive zip dumps | They are full-corpus archives of the same study records the API serves. | The dump loader rule in [Dump loaders](#dump-loaders). |

## INSPIRE-HEP (`bibliofabric.inspirehep`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `format=` values of the search routes (`bibtex`, `latex-eu`, `marcxml`, and the rest) | They return the same records in other formats. `params={"format": ...}` sends one today, and `Page.meta` carries the format links. | A caller that needs a typed multi-format search. |
| Author email addresses and bulk harvesting | The API hides email fields without authentication and does not allow bulk harvesting of author emails. | Nothing on our side. The API forbids it permanently. |
| The full-corpus dump | INSPIRE publishes no dump smaller than the full corpus, so no real file fits a test fixture. | The dump loader rule in [Dump loaders](#dump-loaders). |

## HAL (`bibliofabric.hal`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `wt=xml-tei`, `bibtex`, `csv`, `endnote`, `rss`, and `atom` renderings | They carry the same records as the JSON the client reads. | A caller that needs one of these formats. |
| OAI-PMH harvesting | The client wraps the search API, whose records the OAI-PMH endpoint exposes too. | A caller that needs the OAI-PMH flow itself. |
| The authentication and deposit routes | They need an HAL account, and depositing a document is a write route. | The authentication route once credentials enter a client's scope; deposit stays out of scope. |
| `/ref/metadata` | It answers HTTP 500 upstream. The typed `metadata()` list sits in `/ref/metadatalist`, which the client wraps. | The service fixing the route. |
| `/search/authorstructure` | Its parameters did not answer a usable Solr envelope in the live probe. | The route returning a Solr envelope like the other search routes. |

## DBLP (`bibliofabric.dblp`)

DBLP fronts every host with the [Anubis](https://anubis.techaro.lol)
proof-of-work challenge, API routes included. The client does not solve
challenges; a caller passes an `http_client=` that carries the cookie of one
browser pass through https://dblp.org.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| A JSON form of the record pages (`/rec/{key}.json`) | The route does not exist and answers 404; the XML record page is wrapped. | The service adding a JSON record route. |
| The `/pid/{pid}.xml` person home page | It is a per-person publication listing, heavy to fetch, and outside the search API of the FAQ. | A caller that needs it, then a typed wrapper. |
| The venue listing pages | They are HTML pages for people, not an API. | A machine-readable form of the listings. |
| `format=jsonp` | It wraps the JSON in a JavaScript callback for browsers, and the client always requests JSON. | A caller that needs JSONP. |
| A completion-only endpoint | No separate endpoint exists; the completions arrive with every search page in `Page.meta["completions"]`. | The service adding one. |
| The XML and RDF dumps | They are the full corpus, so no real file fits a test fixture. | The dump loader rule in [Dump loaders](#dump-loaders). |

## GLEIF (`bibliofabric.gleif`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The documented routes `/legal-entities`, `/registered-entities`, `/filtering`, and `/lei-files` | The API answers 404 for all four. | The service adding the routes. |
| The Golden Copy and daily delta files of lei.info | They are full-corpus dumps of the same LEI records the API serves. The project ships no loader for them, by decision. | Nothing on our side. |

## Dryad (`bibliofabric.dryad`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Dataset, version, and file downloads | They answer 401 without an application token. | A Dryad application client id and secret. |
| The `/processor_results` routes and the `/test` auth probe | They serve an authenticated internal flow, and the public reads do not need them. | A caller with a use for them. |

## Figshare (`bibliofabric.figshare`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `/account` routes, `/token`, and the private and write reads | They serve the account of an authenticated user. | A caller with credentials, then a decision to wrap private reads. |
| `/symplectic`, `/institution/hrfeed`, and stats.figshare.com | They serve institution integrations and a separate statistics host. | A caller that needs one of them. |
| The OAI-PMH endpoint | The client wraps the search API. | A caller that needs the OAI-PMH flow itself. |

## NIH RePORTER (`bibliofabric.nihreporter`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The bulk export at reporter.nih.gov | It is a full-corpus dump of the same records the search routes serve, and no real file fits a test fixture. | The dump loader rule in [Dump loaders](#dump-loaders). |
| `/v2/AppSettings/getSettingByName` | It is an internal route of the documentation site, not a public data route. | Nothing on our side. |
| Replaying a stored `search_id` | The route accepts `params={"search_id": ...}`, and no typed keyword covers it. | A decision to type it. |
| `criteria.publications_search` | The OpenAPI document lists the key, and the live API ignores it under both key spellings. | An upstream fix. |

## Dataverse (`bibliofabric.dataverse`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The write routes | Create and publish datasets, upload and replace files, manage dataverses, roles, and permissions, and the SWORD API change upstream state and need an API key. Writes stay out of scope for every client. | A decision to add write scope; the client already takes an optional `DATAVERSE_API_KEY`. |
| The metadata subset selection on version metadata (`?exclude=blocks/fields`) | The whole-block read returns typed fields per block, which covers the wrapped use. | A caller that needs a subset read. |
| The per-dataset citation metadata routes (`/api/datasets/{id}/metadata/datacite` and similar) | The `export` route answers the same metadata in each exporter the installation defines. | A caller that needs one of the typed variants. |
| The file extras: `dateCitations`, the DDI codebook variants, file provenance, and per-file `downloadCount` and `dataTables` | They are per-file and per-dataset extras of the files bundle; the wrapped downloads take `export` and `output_format=` where the API offers them. | A caller that needs one of them. |
| `dirindex`, Make Data Count per-dataset metrics, the licenses list, dataset types, guestbooks, notifications, `mydata`, `/api/pids`, harvest server management, user routes, and featured items | They serve curation and account workflows that public harvesting does not need, and several of them need an API key. | A caller with a curation use, then a decision to wrap authenticated reads. |
| Batch download by id list (`/api/access/datafiles`) | It needs a POST body, and the client wraps downloads as GET reads. | A caller that needs it, then a typed wrapper. |

## Software Heritage (`bibliofabric.softwareheritage`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The graph API on `graph.softwareheritage.org` | It is a separate host whose routes need a token. | A token and a decision to wrap authenticated access. |
| The vault cook, save, bulk save, and add-forge POST routes | They schedule vault bundles and archive saves upstream, so they are write routes. The status, listing, and download reads are wrapped. | The write scope decision. |
| `saves.bulk_request` reads and the `provenance` routes | The client wraps them, and they answer 401 without authentication. | A token that raises the anonymous limits. |
| The webhook receiver routes | They receive callbacks at a caller-owned host. | A caller that runs a receiver. |
| The deprecated `/vault/directory/` and `/vault/revision/gitfast/` routes | They are deprecated aliases of the wrapped vault routes. | Nothing on our side. |

## Open Policy Finder (`bibliofabric.openpolicyfinder`)

Every route needs an API key, and none was available, so no live check ran.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Live verification of the wire behavior, error paths, and model shapes beyond the published contract | The gateway answers 403 on every path without a key, so the tests run against fixtures written from the published developer pages and metadata schema. | An API key, then a live pass over the wrapped routes. |
| A published OpenAPI document | The gateway is not publicly fetchable without a key. | Jisc publishing the spec, or spec access through a key holder. |
| The `format` parameter | The developer pages say JSON is always returned and the parameter is no longer supported. | Nothing on our side. |

## OSF Preprints (`bibliofabric.osfpreprints`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The write routes: `POST /preprints/`, `PATCH /preprints/{id}/`, the `/relationships/node/` methods, the preprint and actions request routes, and the moderator and subscription `PATCH`/`DELETE` calls | They change upstream state and need an OSF personal token. Writes stay out of scope for every client. | A decision to add write scope. |
| The preprint lists of other sources (`/nodes/{id}/preprints/`, `/users/{id}/preprints/`, `/users/{id}/draft_preprints/`, `/collections/{id}/linked_preprints/`) | They belong to the nodes, users, and collections sources, which have no client yet. | Those clients. |

## Gateway to Research (`bibliofabric.ukrigtr`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Iterating the merged `/outcomes` route and `batch_get` on the merged route | The merged route repeats records across pages, so `iterate()` and `collect()` raise `ConfigurationError` on it, and `batch_get` is disabled because upstream ignores id filters. Both raise before sending. | Upstream serving distinct records per page on `/outcomes` and honoring id filters. |
| `/outcomes/exploitations`, `/outcomes/otherresearchitems`, and `/outcomes/researchdatabasesandmodels` | The upstream API answers 404 for all three; the records still appear in the merged `/outcomes` stream, which the client wraps. | The upstream API serving the routes. |
| The `text/csv` representation of the v3 list routes (`/persons`, `/organisations`, `/awards`, `/outcomes`) | The routes answer CSV when the `Accept` header asks for it, with flat columns the OpenAPI document lists per route; the client requests JSON and models the typed records instead. | A use case that needs the CSV view. |
| The website content API (`/api/content/search/project` and friends) | It renders the gtr.ukri.org pages and sits outside the v3 OpenAPI document and its route and field contract. | UKRI documenting the content API in the OpenAPI file. |

## CORE (`bibliofabric.core`)

No live check ran: the production host did not answer, so the tests run on
fixtures written from the published OpenAPI document and recorded production
payloads.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Live verification of the wire behavior and field typing beyond the document and recorded payloads | No live check ran against the production host. | A reachable production host and an API key, then a live pass. |
| Scroll search paging (`scroll=true`/`scrollId`) | The published document defines no scroll parameter; recorded responses carry `search_id` instead. | A scroll contract back in the OpenAPI schema, or a live check. |
| The `/collections` route | It is absent from the OpenAPI document: no path, no schema, and not in the search enum. | The route's publication in the spec, or a live docs check. |
| Batch retrieval | CORE v3 publishes no batch route, so `batch_get()` raises `ConfigurationError`. | An upstream batch route. |
| `sort` and `select` on plain search | The document lists them only on the aggregate route body, so `search()` rejects them. | A documented sort and select contract on the GET and POST search. |
| The full-corpus dataset snapshots | They are a bulk product with no file small enough for a test fixture. | The dump loader rule in [Dump loaders](#dump-loaders). |

## RAiD (`bibliofabric.raid`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `contributor`, `organisation`, and `relatedObject` query aliases | They are not modeled; the canonical `orcid`, `ror`, and `doi` filters cover them, and `params=` passes an alias through raw. | Nothing on our side. |
| ETag conditional polling with `If-None-Match` | No client method by design; the 304 flow works through `client.request(..., headers={"If-None-Match": etag})`. | A caller that needs it, then a typed wrapper. |

## NSF Award Search (`bibliofabric.nsfawards`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `GET /folders.json`, `GET /organizations.json`, and `GET /download` | No such routes exist upstream. The organizations data lives at `/v2/orgNames`, which the client wraps as `client.lookups.org_names()`, and the export files live in the S3 listing that `client.exports` wraps. | Nothing on our side. The catalog rows that named the three routes were wrong. |
| `GET /v2/s3/download-url?filename=...` | Answers 404 live; the listing already carries a presigned URL per file, which `download()` uses. | Nothing unless NSF restores the route. |
| `GET /v2/orgAggregation` | The endpoint exists in the web app bundle but was not probed, so the response shape is unverified. | One live probe to fix the response shape. |
| The `pgmRefsLookup` record shape | The route answers 200 with `[]` for every tested input, including documented codes, so only the `code` key is typed. | A non-empty live response. |
| JSONP (`callback=`) | Not a JSON API concern. | Nothing on our side. |

## Mir@bel (`bibliofabric.mirabel`)

The three `/mes/` routes (`acces`, `acces/changes`, `titres`) are wrapped from
the OpenAPI description and covered by mocked tests. Every one of them needs a
partner key, and none was available, so no live check ran.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Live check of the `/mes/` routes | They need a partner key (`MIRABEL_PARTNER_KEY`), and none was available. | A partner key, then one smoke call per route. |
| The merged-id 3xx redirect body | Handled in code; probing ids 1 to 3 found no live merged id. | Any known merged `/titres/` or `/revues/` id. |
| A platform (ressource) listing | Upstream has no public listing route. | Upstream adding the route. |
| A journal CSV or data dump | Mir@bel publishes no dump; full harvests run as windowed `/titres` searches. | Nothing on our side. |

## MeSH (`bibliofabric.mesh`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `/lookup/qualifier` and `/lookup/synonym` | The routes do not exist upstream (404 HTML page). The live routes are `/lookup/qualifiers?descriptor=` and `/lookup/term`, which the client wraps. | Nothing on our side; recorded in the upstream quirks page. |
| The `.rdf`, `.n3`, `.ttl`, and `.html` serializations of a record | They carry the same record as the `.json` route the client reads, untyped. | A consumer that needs a typed RDF model. |
| SPARQL CONSTRUCT | Served as raw text through `query_text()`, not typed. | A JSON-LD model for it. |
| The annual N-Triples dump (`mesh.nt.gz`) | The full vocabulary is far beyond a test fixture, so no loader was built. | The dump loader rule in [Dump loaders](#dump-loaders). |

## Lobid-GND (`bibliofabric.lobidgnd`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `GET /gnd/context.jsonld` | JSON-LD context metadata, not a data route. | A consumer that needs schema introspection. |
| The RDF serializations (`/{id}.rdf`, `.ttl`, `.nt`, and the Accept-header forms) | RDF graph representations, and the distribution carries no RDF library. | An rdflib-based helper or core RDF support. |
| HTML content negotiation | A browser representation, not data. | Nothing on our side. |
| `format=json:<field templates>` | A templating dialect beyond a field list. | A consumer that needs templated suggest labels. |
| `exists()` | Upstream answers HTTP 500, not 404, for a missing id on GET and HEAD. | Upstream fixing the missing-id status code. |
| Offsets past 9,999 | The Elasticsearch window: upstream answers 500 at `from` near 10,000 and silently resets at the boundary. | Nothing on our side; `download_jsonl()` reads the full result set. |

## Identifiers.org (`bibliofabric.identifiersdotorg`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `GET /restApi/profile/{entity}` | Answers 401; the ALPS metadata is not public. | Upstream making the profile public. |
| `POST /prefixRegistrationApi/registerPrefix` and the 17 `validate*` routes | A registration write workflow, not registry reads. | Nothing; permanently out of scope unless the scope changes. |
| The metadata service (`metadata.api.identifiers.org`) and the SPARQL endpoint | Different services, outside the resolver-plus-registry scope. | A separate client for those services. |
| `getResolverDataset?rewriteForEmbeddedPrefixes=true` | An experimental flag, tested upstream only. | Upstream declaring it stable. |
| The undocumented HAL sub-resource routes (`namespaces/{id}/resources`, `resources/{id}/institution`, and siblings) | Undocumented and overlapping with the search routes. | Upstream documenting them. |
| `locations/search/findByCountryCode` | Answers the same record as `locations.get()`. | Nothing on our side. |

## HK-dir kanalregister (`bibliofabric.hkdir`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `POST streamCsvData` and `POST streamJsonData` | The same query data in streaming serialization; no new records. | A user need for chunked reads of very large query answers. |
| The health text at `GET /api/krtabeller/` | A plain-text status line, not data. | Nothing on our side. |
| The DBH statistics tables behind `dbh.hkdir.no/api/` | A different API surface, credential-gated through JWT or Feide, with small counts. | An explicit HK-dir DBH statistics scope in a later wave. |
| The `select=` projection (DBH `variabler`) | The client always sends `variabler: ["*"]`; the projection vocabulary is not modeled. | A typed projection model. |

## Signposting (`bibliofabric.signposting`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| HTML `<link>` signposting | Springer and others put signposting in the HTML head instead of the HTTP header. | A decision to parse HTML landing pages. |
| Bypassing the Harvard Dataverse WAF challenge (HTTP 202, no links) | A CAPTCHA-style challenge, not a protocol behavior; an empty result is the honest answer. | Nothing on our side. |
| `author` links on a live server | Implemented and tested from the signposting.org example header; no swept server served them. | A live provider that serves `author` (Frontiers stopped). |

## JUFO (`bibliofabric.jufo`)

The nightly `massa.json.zip` dump ships with a loader: `iter_dump_records()`
streams a downloaded zip as validated `Channel` records. The v2 routes ship
under `client.v2`: a paged full-record search, channel by id, and the
license and open-access fields. The upstream pages name no data license for
the dump.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `virta-additions-massa.json.zip` dump | A full-corpus nightly file with its own schema (`Jufo_ID`, `JulkaisunTunnus`, `CreatedAt`, `ModifiedAt`); no slice is small enough for a fixture. | The dump loader rule in [Dump loaders](#dump-loaders). |
| A dedicated v2.1 target | The `/v2.1/` path answers today, but the wiki names no stable v2.1 contract, and its documented ISBN-array change was not observed live; the v2 model already accepts both ISBN wire forms. | The upstream documents a v2.1 schema that differs from `/v2.0/`. |

## PubMed (`bibliofabric.pubmed`)

NCBI retired the PMC OA Web Service on 2026-08-25 with the PMC Article
Dataset changes, so nothing wraps it.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The PMC OA Web Service (`oa.fcgi`) | NCBI retired the service on 2026-08-25; both hosts answered HTTP 404 during verification. | Nothing. Bulk PMC content moved to the PMC Article Datasets distribution, a full-corpus dump a later loader could wrap. |
| `efetch` `rettype=medline` and `rettype=html` | Plain-text formats; the client sends `retmode=xml`, which answers the full record regardless of `rettype`. | A caller that needs the plain-text formats. |
| `PubmedBookArticle` records in `efetch` answers | Book records are a different XML tree; the parser skips them and the docs say so. | A typed book model. |
| `esummary` and `efetch` through form-encoded POST | Only relevant for single requests over 200 ids; the client chunks GETs at 200 ids. | Nothing. |
| Other E-utilities databases (protein, gene, and so on) | The resources default to `db=pubmed` and the models are PubMed-shaped; `params={"db": ...}` passes other databases through. | Per-database docsum models. |
| The PMC OAI-PMH service and the BioC API | Separate services beside the E-utilities database, outside the PubMed client's scope. | A request for either service. |

## re3data (`bibliofabric.re3data`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `/api/v1` list and detail routes | Legacy schema 2.2; the list ignores every query parameter, which makes it the only unfiltered full index. | A schema-2.2 client or a stated need for the unfiltered corpus. |
| The `/api/beta` list and detail routes | Schema 2.2 with the old filter vocabulary (`205 Medicine` subjects, `dataProvider` provider types). | A stated need. |
| `/api/opensearch/suggest` and `/api/opensearch/opensearch.xml` | Search-completion feeds, not repository data. | A typed need. |
| The remaining about 30 v40 list filters (`dataUploads[]`, `pidSystems[]`, `apis[]`, and so on) | Reachable today through raw `params=`. | Typed filter fields on request. |
| `count` and `batch_get` on both resources, `get`/`exists` on the list resource, and `search`/`iterate` on the detail resource | No upstream route serves them. | Nothing; the routes do not exist. |

## VIAF (`bibliofabric.viaf`)

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `/processed/{code or id}` and `/processed/search/processed` | The processed search answered `numberOfRecords` 0 for normal CQL in live probes, and the id route answered 404. | Upstream fixing or documenting the routes. |
| MARC XML, RDF, and JSON-LD cluster variants | The client reads the default XML representation only. | A consumer that needs a typed crosswalk model. |
| The full-corpus dumps | VIAF gates them behind an OCLC download agreement; no open bulk endpoint exists. | The agreement, then the dump loader rule in [Dump loaders](#dump-loaders). |

## NASA ADS (`bibliofabric.nasads`)

No live check ran: no ADS token was available, so every
model is built from the published documentation.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| A live check of every route | Zero live requests were sent; the shapes come from the published notebooks and OpenAPI file. | An ADS token, then one smoke call per resource. |
| The `tokens.parse()` answer shape | The help page names the route but publishes no schema. | One live call with a token to fix the `Token` model. |
| The export GET route answer encoding | The spec says a JSON string; the live encoding is unverified. | One live call. |
| `/search/qtree` and `/search/tvrh` | Query parse tree and table-of-contents view, outside the client's coverage. | A request for them. |
| The metrics answer shapes | No live check ran; the fixtures are documentation samples built from the OpenAPI schema and the `Metrics_API_Python` notebook. | A live call with a token to confirm keys and value types. |
| The libraries answer shapes | No live check ran; the fixtures are documentation samples built from `biblib.yaml` and the `Libraries_API_Python` notebook. | A live call with a token. |
| `/metrics/detail` | Per-bibcode, year-by-year detail counts, not part of the client's coverage. | A request for it. |
| `vault/query2svg/{queryId}` | Returns an SVG image for interface embedding, not typed data. | A request for image access. |
| The vault myADS notification routes (`vault/notifications*`) | A mostly write-side notification surface, outside the read scope. | A request for a myADS reader. |
| The author affiliation, citation helper, journals, objects, reference parsing, resolver, graphics, classic import (harbour), orcid, and visualization services | Separate surfaces on the same host, outside the client's coverage. | Each needs its own client. |
| The `q` length cap of 1,000 characters | Documented but not enforced by the client. | A policy decision after live use. |

## BASE (`bibliofabric.base`)

No live check ran: the developer pages sit behind a proof-of-work gate, so
the client is built from archived copies of the Interface Guide.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| `format=json` answers | The guide publishes no JSON example and no live check was possible. | A documented JSON sample or live access to build models from. |
| The BASE OAI interface and metadata dumps | A partner-gated full-corpus dump with no small testable file. | Partnership credentials, then the dump loader rule in [Dump loaders](#dump-loaders). |
| Typed facet models | Facet counts stay the raw dict in `Page.meta`. | A request for typed facets. |

## Open Library (`bibliofabric.openlibrary`)

The client covers the public read routes of the main host: the works,
authors, and subjects search index, work, edition, and author records, ISBN
lookups, subject pages, and the covers service.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The Books API (`/api/books`) | The route serves the same record data the search index and the `/books/{olid}.json` route already provide, and the live probe answered an empty object, so no client method adds data today. | A documented field only that route serves, verified live. |
| The "search inside" full-text API | A separate index with snippet results and no metadata fields; it answers a different question than catalog search. | A request for full-text snippet search. |
| Reading-log, ratings, notes, and lists routes | Patron-account reads and all write routes are out of scope for every client. | A decision to cover patron-account reads. |
| Recent changes and admin routes | Maintenance and administrative surfaces, out of scope. | A request with a concrete use case. |

## OpenAPC (`bibliofabric.openapc`)

The client reads the versioned release archive that OpenAPC publishes on
Zenodo: the release list of the record family, the newest or a pinned
release, the release zip download, and the five harvest CSVs as bytes or
row iterators.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The per-institution CSVs in `data/` | Hundreds of contributor files with unstable names; the harvest reads only the five aggregate CSVs. | A concrete use for the contributor files. |
| Cleaning and typing of the cells | OpenAPC writes `NA`, `TRUE`/`FALSE`, and mixed decimal formats; coercion stays with the consumer so its behaviour cannot drift. | A typed-model request from a second consumer. |
| Writes | OpenAPC accepts submissions on GitHub, not through Zenodo. | An upstream ingest API. |

## JCT (`bibliofabric.jct`)

The client reads the two CC0 CSV exports that the Journal Checker Tool
publishes: the agreement index and one journal-and-institution sheet per
agreement. The index is one file of about 600 rows and returns as a list,
so there is no `iterate()`.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The documented JSON compliance routes (`/calculate`, `/ta`, `/tj/{issn}`, `/funder_language/{funder}`) | They answer per-query compliance checks, not the agreement data the client wraps. | A caller that needs them, then a third resource. |
| The `ta_search` route | Undocumented upstream, and it answers agreement stubs for one ISSN or ROR, so it cannot enumerate the index. | Upstream documenting the route. |
| Parsing and normalization of the CSV cells | Cells stay verbatim strings, so cleaning cannot drift with a library release; callers parse dates, strip values, and normalize ISSNs. | A typed-model request from a second consumer. |

## Open Textbook Library (`bibliofabric.opentextbooklibrary`)

The client covers the JSON catalog: textbook search, textbook records with
their reviews and formats, the subject directory, and per-title MARC records.
The catalog grew during the live sweep and answers 200 empty past its last
page, so a long `iterate()` run stops on its own.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The CSV, RSS, and Atom serializations of the catalog | Alternate serializations of the JSON routes the client already covers. | A caller that needs them. |
| MARCXML | The library serves MARC only as plain text at `/textbooks/{id}.marc`; a MARCXML request answers 406. | Upstream serving MARCXML. |
| `subjects.get()`, `subjects.count()`, and `subjects.batch_get()` | `/subjects/{id}.json` answers the subject's textbooks, not a subject record; the client exposes it as `client.textbooks.by_subject(id)`. | Nothing; the route is covered where its data is. |

## iCite (`bibliofabric.icite`)

`bibliofabric.icite` fetches publications by PMID only, and the coverage is
biomedicine (PubMed). The API has no search, paging, sorting, or field
selection, and the current deployment ignores the parameters that request
them.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Search, paging, sorting, and field selection | The API has none; `fields`, `exclude_fields`, and `format=xml` answer byte-identical responses, so the client does not send them. | Upstream implementing the parameters. |
| A legacy-versus-current record switch | The `legacy_vs_current` parameter answers the same bytes; only `format=csv` changes the answer. | A live difference between the two views. |
| The parameterless first-1000-records answer | `GET /pubs` without `pmids` dumps the first 1000 records (also for any unknown path); the client keeps PMID-based access because the dump has no ordering contract. | Upstream documenting that route. |
| ORCID ids on records | iCite publishes none. | Upstream adding the field. |

## DOAB (`bibliofabric.doab`)

The client reads the DSpace REST search and the OAI-PMH endpoint. DOAB gates
the REST API by source address; OAI-PMH answers from any network, and the
`xoai` prefix carries the DOIs and `dc.type` that `oai_dc` drops.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| A live check of the `/rest/search` envelope and the `apikey` parameter | The REST gate answers `403` from this network, so the envelope (a JSON array of items) follows the documented schema; re-verify before production use. | One live call from an address the gate allows. |
| `works.count()` | The search response reports no total. | Upstream reporting one. |

## OAPEN Library (`bibliofabric.oapen`)

The client reads the same DSpace search and OAI-PMH surfaces as DOAB (through
the shared `bibliofabric.dspace` module); OAPEN documents no API key.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| A live check of the `/rest/search` envelope | Same address gate as DOAB; the envelope follows the documented schema. | One live call from an address the gate allows. |
| `works.count()` | The search response reports no total. | Upstream reporting one. |

## OpenStax (`bibliofabric.openstax`)

The client wraps the public CMS book catalog of openstax.org, about 130
textbooks. Validation failures answer HTTP 200 with a `message` body and no
`items` key, which the unwrapper turns into `APIError`.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The exercises API (`exercises.openstax.org`) | Needs OAuth; it is a separate surface from the public catalog. | A request that brings credentials. |
| A subject listing or subject-filtered search | Subjects are embedded fields on each book, not a CMS page type. | Upstream adding a subject page type. |
| `books.batch_get()` | The API has no batch route (`?id=1,2,3` answers nothing). | Upstream adding one. |

## PubTator 3 (`bibliofabric.pubtator`)

The client wraps the five read routes of the NCBI PubTator 3 API. The API
needs no key and asks callers to stay at 3 requests per second.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `concepts` filter of the export route | Upstream ignores it (answers still carry other biotypes, bogus values are accepted), so the client does not send it; filter parsed annotations by `infons.type`. | An upstream fix. |
| POST variant of the export route for very long id lists | Only relevant above 100 ids per request; the client chunks GETs at 100 ids, which keeps retries. | Nothing. |
| The NCBI FTP annotation dump (`ftp.ncbi.nlm.nih.gov/pub/lu/PubTator3/`) | A full-corpus file distribution, not an API route; a dump loader is a separate piece of work. | A request for whole-corpus harvesting. |
| Typed facet models for the search route | The upstream facet field set is undocumented; facets stay raw on `Page.meta`. | Documented facet fields. |
| The old PubTator API on `CBBresearch` hosts | Superseded by PubTator 3 with a different contract. | Nothing. |

## NSSD (`bibliofabric.nssd`)

The client covers the keyless POST search of the National Social Sciences
Database, with queries coded into the NSSD search fields, and the article
records with their landing URLs. The portal's terms forbid systematic bulk
downloading, which the default pace of 1 request per second respects.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Sort support | An unknown sort value answers zero rows instead of an error, so the client sends no sort and results keep the server order. | Upstream documenting the sort keys. |

## Yiigle (`bibliofabric.yiigle`)

The client covers the open search of the Chinese Medical Association journal
platform: faceted search and article metadata with DOIs and citation counts.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Full-text access | Full text sits behind a subscription on the site, and the client reads the open metadata only. | A subscription and an upstream full-text route. |

## Wanfang (`bibliofabric.wanfang`)

The client covers the Wanfang Data open API: mandatory PQ search across the
journal, thesis, and conference collections, and document details. The
paging window is 5,000 records, and the client raises `ConfigurationError`
past it.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| The `/vectorsearch/query` route | Semantic vector search, outside the PQ search the client wraps. | A request for it. |
| A live check of the batch filter and header casing | The client never ran with a real key; the `Id:(a OR b)` batch syntax and the `X-App-Key` header casing follow the documented API. | One live call with a subscribed `WANFANG_API_KEY`. |

## OLS (`bibliofabric.ols`)

The client covers the three term routes bibliofabric callers need from the
EBI Ontology Lookup Service 4: Solr search, Solr select (autocomplete), and
single-term reads with synonyms.

| Item | Why it is deferred | Unblocked by |
|---|---|---|
| Ontology-level routes (`/api/ontologies`, individuals, properties, parents, children, ancestors) | Hierarchy walks are a separate concern; the client covers term discovery and reads. | A caller that needs ontology metadata or hierarchy traversal. |
| `start`-based paging for search and select | One call answers up to `rows` hits; deep Solr paging has no use in the current callers. | A caller that needs paged term exports. |
| The `/api/terms?iri=` shortcut route | The per-ontology path form covers the same records and is the form the OLS4 UI itself uses. | Nothing. |
| `is_obsolete` filtering | Search answers carry no such flag; retired classes stay in the results. | Upstream exposing an obsolete flag on docs. |
