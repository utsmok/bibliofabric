---
title: "Ecosystem roadmap and architecture"
---

# Ecosystem roadmap and architecture

`bibliofabric` is one distribution. The core and the sixty-five clients built in
Wave 1, Wave 2, and the follow-up batches ship together as subpackages named
after their sources; the wave clients merged into the distribution in 0.9.0.
This roadmap keeps the wave names as history.

The `bibliofabric` monorepo is designed as a three-layer open scholarly
infrastructure stack:

```text
Layer 3: Canonical Entity Fusion (bibliocanon)
         Multi-source PID resolution, per-field Claim provenance,
         license governance, SQLite/DuckDB cache, lossy exporters
                              ▲
Layer 2: Modular Single-Source Client Libraries
         Merged in 0.9.0: bibliofabric.openaire (OpenAIRE),
                  bibliofabric.openalex (OpenAlex),
                  bibliofabric.crossref (Crossref)
         Wave 1 (built): ROR v2, Zenodo, DataCite,
                  OpenCitations, DOI RA/ConNeg, Semantic Scholar, ORCID v3,
                  Europe PMC, Wikidata, DOAJ v4, ISSN Portal
         Wave 2 (built, thirty-three clients): arXiv, bioRxiv and medRxiv,
                  ClinicalTrials.gov, INSPIRE-HEP, HAL, DBLP, GLEIF, Dryad,
                  Figshare, NIH RePORTER, Dataverse, Software Heritage,
                  Open Policy Finder, OSF Preprints, Gateway to Research,
                  CORE, RAiD, NSF Award Search, Mir@bel, MeSH, Lobid-GND,
                  Identifiers.org, HK-dir, Signposting, JUFO, PubMed,
                  re3data, VIAF, NASA ADS, BASE, Open Library, OpenAPC, JCT
         Follow-up (built, eight clients): Open Textbook Library, iCite,
                  DOAB, OAPEN Library, OpenStax, PubTator 3,
                  Thoth, OA Forward Registry
         Chinese regional sources (built, three clients): NSSD, Yiigle,
                  Wanfang Data
                              ▲
Layer 1: bibliofabric Core Framework
         Async + generated sync HTTP, auth, retries, throttling, paging,
         batching, streaming, identifier normalizers, typed Resource[E]
```

Each single-source library stays lean, typed, and faithful to its upstream API
schema. Cross-source entity deduplication and conflict resolution live in the
canonical fusion layer above them. Export to the bibliographic exchange
formats is the exception: the core writes BibTeX, RIS, Web of Science
tagged plaintext, and bibliometrix rows from any client's work models.

## 2025 to 2026 academic API ecosystem shifts

API choices and build order reflect concrete platform changes across the
scholarly metadata ecosystem in 2025 and 2026.

OpenAlex moved to usage-based daily budgets. A free API key grants $1.00 per
day (resetting at midnight UTC and required for cursor paging past page 1),
alongside prepaid credits and institutional tiers, and the responses expose
`X-RateLimit-Credits-Used` and `cost_usd`. Free and CC0 complementary sources
such as DataCite, Europe PMC, OpenCitations, Semantic Scholar, ROR, and DOAJ
are increasingly valuable so that pipelines avoid spending OpenAlex budget on
metadata and crosswalks served elsewhere for free.

The Crossref Event Data public API was sunset on April 23, 2026, and its
historical dump is archived on Academic Torrents; the Crossref Data Citation
API (`/beta/datacitations/`, targeting GA late 2026) replaces it. Retraction
Watch data is now integrated into Crossref REST (`updated-by` /
`update-type:retraction` with `source: retraction-watch`) alongside a daily
GitLab CSV (`crossref/retraction-watch-data`). The Crossref Open Funder
Registry is formally transitioning into ROR (2024 to 2026); keep `/funders`
for the legacy `10.13039/...` to ROR crosswalks.

The ROR API and schema v1 were sunset in late 2025. ROR v2
(`api.ror.org/v2/organizations`, with v2.1 adding continents, domains,
timestamps, and the affiliation matcher: `?affiliation=` returns up to ten
candidates scored 0 to 1 and sets `chosen: true` on the one it recommends
as the default match, on none when the best score is too low) is required
and now serves as the canonical registry for both organizations and
funders.

Open Policy Finder (Jisc) replaced the legacy Sherpa RoMEO and Juliet
services (`v2.sherpa.ac.uk` retired July 2026) at
`api.openpolicyfinder.jisc.ac.uk`, using `x-api-key` header authentication
under CC BY-NC-ND 4.0. OpenDOAR migrated onto the same API and paused new
submissions and updates pending review until January 2027.

OpenCitations consolidated its services: legacy `COCI`, `POCI`, and
`/index/v1` are deprecated or archived in favor of the unified Index v2
(`api.opencitations.net/index/v2`) and Meta v1
(`api.opencitations.net/meta/v1`).

Unpaywall retired `/v2/search` in September 2026 (`410 Gone`, redirecting
callers to OpenAlex). The single-DOI lookup (`GET /v2/{doi}?email=...`)
remains active at 100k calls per day.

DOAJ API v1 to v3 are deprecated; API v4 (`doaj.org/api/v4`) is the active
CC0 endpoint.

arXiv completed its cloud and database migration (arXiv-CE) in October 2026
and spun out as an independent nonprofit; Atom 1.0 XML and OAI-PMH remain the
primary machine interfaces.

## Gaps in the original three clients

`bibliofabric.openaire` (OpenAIRE), `bibliofabric.openalex` (OpenAlex), and `bibliofabric.crossref` (Crossref)
already provide broad scholarly literature coverage, but leave five gaps. The
[Wave 1 libraries](wave-1-libraries.md) cover most of the first four gaps
with public read clients. The other sources named below stay Wave 2
candidates.

1. The first gap is authority registries and PID crosswalks. It covers
   canonical organization and funder hierarchies (ROR v2, GLEIF LEI),
   researcher-asserted profiles (ORCID v3), journal OA, APC, and preservation
   metadata (DOAJ v4, the ISSN Portal and Keepers, Open Policy Finder),
   universal PID bridging (Wikidata), and DOI Registration Agency routing
   (`doi.org/ra`).
2. The second gap is research data and software. Crossref is
   literature-centric and OpenAlex lacks file manifests, concept↔version
   DOIs, checksums, and intrinsic code identifiers. DataCite, Zenodo
   (InvenioRDM), Dryad, Dataverse, Figshare, and Software Heritage fill this
   gap.
3. The third gap is abstracts and full-text or bio-annotations. Crossref
   lacks abstracts for many publishers and OpenAlex omits restricted
   abstracts. Europe PMC, Semantic Scholar, PubMed, and CORE v3 provide rich
   abstracts, full-text links, and text-mined entities.
4. The fourth gap is auditable citations and citation semantics.
   OpenCitations provides fully CC0 auditable citation links (OCIs) and OMID
   crosswalks; Semantic Scholar adds influential citations, TLDRs, citation
   intents, and SPECTER2 embeddings.
5. The fifth gap is preprint versioning and research integrity. arXiv and
   bioRxiv/medRxiv track preprint versions and preprint↔journal publication
   links; Retraction Watch and Crossref Crossmark provide safety-critical
   retraction coverage.

## Consolidated build-order roadmap

### Phase 0: core enablers and existing-client extensions

Phase 0 is done. Per-client headers, the JSON:API unwrapper, and the ISBN,
ISNI, Wikidata, GND, and VIAF normalizers ship in `bibliofabric` 0.8. Later
releases add the POST search dialect, the RFC 5988 `Link` header
parser with the `_next_cursor` hook, the shared SPARQL sender, the XML
decoder `decode_xml`, and the shared OAI-PMH harvester, which
`bibliofabric.arxiv` and `bibliofabric.zenodo` mount as `client.oai`. The
existing-client extensions are built: `bibliofabric.crossref` has
`client.data_citations` for the beta Crossref Data Citation route and
`Work.retractions` / `Work.is_retracted` for the Retraction Watch data, and
the OpenAlex docs describe the credit and cost headers
(`X-RateLimit-Credits-Used`, `cost_usd`). The `bibliofabric.ids` normalizers
also ship `normalize_raid()` and `is_raid()` for RAiD handle paths, and the
LEI, ARK, SWHID, and SPDX normalizers. The limiter enforces request windows
such as daily quotas and holds a rate class when the quota headers of a
response report the quota spent; `bibliofabric.nasads` uses both, and
`bibliofabric.openalex` uses the quota headers. `QueryDialect` covers cursors sent in a
request header, booleans sent as `1`/`0`, and a minimum page size.

After these enablers, work moves to Phase 2 and the Wave 2 specialists, and
then to Phase 3 and the `bibliocanon` fusion layer.

### Phase 1: Wave 1 authorities and open scholarly graphs

Wave 1 targets the sources with the highest canonical ROI, open/free access,
and clean REST/JSON. A restrictive data license does not rule a source out:
`bibliofabric` ships an interface and never redistributes data.

The wave adds authorities and routers: ROR v2 (plus the Zenodo dump loader
and the FundRef crosswalk), ORCID v3.0, DOAJ v4, DOI RA and content
negotiation plus ISSN Portal content negotiation, and Wikidata (REST plus the
`wbgetentities` batch).

The wave adds works, citations, data, and software clients: DataCite REST
(plus optional GraphQL), Semantic Scholar (Graph, Bulk, and the POST batch),
OpenCitations (Index v2 and Meta v1), Europe PMC, and Zenodo (the reusable
InvenioRDM pattern).

All eleven libraries are built under their final names and cover the public
read endpoints of their APIs. See [Wave 1 libraries](wave-1-libraries.md) for
the roster and [Deferred work](deferred.md) for what was left out.

### Phase 2: Wave 2 specialists and shared protocol adapters

The wave adds preprints, data, software, and OA clients: arXiv,
bioRxiv/medRxiv, CORE API v3, Dryad v2, Harvard Dataverse (reusable across
100+ Dataverse instances), Figshare v2, Software Heritage, re3data, and the
open-access catalogs BASE and OpenDOAR. BASE needs registration with an IP
whitelist or an API key. OpenDOAR is served by the Open Policy Finder API,
which paused new submissions and updates until January 2027; the pause does
not block the client.

The wave adds domain indexes and registries: DBLP, INSPIRE-HEP, NASA ADS /
SciXplorer, HAL, ClinicalTrials.gov v2, PubMed / NCBI E-utilities, OSF
Preprints, GLEIF LEI, Open Policy Finder, Open Library, Lobid-GND,
VIAF, Mir@bel, HK-dir, JUFO, NIH
RePORTER v2, NSF Award Search, UKRI GtR, RAiD, Identifiers.org, and MeSH RDF.

The wave adds one shared protocol adapter, the FAIR Signposting
`HEAD`/`Link` resolver. The generic OAI-PMH harvester is built (Phase 0).

Thirty-three Wave 2 libraries are built. `bibliofabric.arxiv` covers the arXiv query
API (search, lookups by id, paging) and the OAI-PMH interface through the
shared harvester. `bibliofabric.rxiv` covers every route of
`api.biorxiv.org` for bioRxiv and medRxiv. `bibliofabric.clinicaltrials`
covers ClinicalTrials.gov v2: study search, record lookups, CSV download,
metadata, search areas, enums, and stats. `bibliofabric.inspirehep` covers
the INSPIRE-HEP API: nine collections, identifier routes, citation formats,
and citing records. `bibliofabric.hal` covers the HAL search API: document
search with cursor paging, lookups by identifier, portal and collection
searches, and the referential tables. `bibliofabric.dblp` covers the DBLP
search API: publication, author, and venue search, completions, and record
pages, behind the Anubis challenge the client does not solve.
`bibliofabric.gleif` covers the GLEIF API: LEI record search, lookups, batch
reads, relationship routes, ISIN mappings, autocompletions, registry code
lists, and CSV, XLSX, and JSON export. `bibliofabric.dryad` covers the Dryad
API v2: dataset search, records, versions, files, reports, and downloads.
`bibliofabric.figshare` covers Figshare API v2: article, collection, and
project search, versions, files, downloads, and vocabularies.
`bibliofabric.nihreporter` covers the NIH RePORTER API v2: project and
publication searches with criteria, counts, and batch reads.
`bibliofabric.dataverse` covers the Dataverse native API: search, collections,
datasets with versions and files, downloads, metadata blocks, server info, and
metrics, against any installation through `base_url`.
`bibliofabric.softwareheritage` covers the Software Heritage archive API:
origins, visits, snapshots, the revision and directory graph, contents, the
known and resolve lookups, vault and save request reads, provenance, and
metadata services.
`bibliofabric.openpolicyfinder` covers the Jisc Open Policy Finder API:
funders, funder groups, publishers, publisher policies, journals, and the
OpenDOAR repository directory as the `repository` item type; every route
needs an API key, and no live check ran without one. `bibliofabric.osfpreprints`
covers OSF API v2: preprint search, filters, records, files, citations,
versions, contributors, and subjects, and the preprint provider network with
its licenses, citation styles, taxonomies, and sub-routes.
`bibliofabric.ukrigtr` covers the UKRI Gateway to Research GTR-3 API:
award, person, organisation, and outcome search and records, award outcomes,
and dataset metadata, under `client.v3`; the retired GTR-2 modules were
removed in 0.24.0. `bibliofabric.core` covers the CORE
API v3: works, outputs, journals, and data providers, with the shared GET and
POST search routes, aggregates, per-record stats, full text downloads,
discovery, and recommendations; no live check ran. `bibliofabric.raid` covers
the RAiD Federation API: RAiD search with cursor paging and the
`updatedSince`/`createdSince` sync windows, lookups by handle, prefix
listings, and the service point directory. `bibliofabric.nsfawards` covers
the NSF Award Search APIs: award search with filters, award records by id
and their project outcomes, facet buckets, the v2 lookup vocabularies, and
the fiscal-year export files. `bibliofabric.mirabel` covers the Mir@bel
API: journal titles in fixed offset windows, title and journal-history
detail, publishers, online-access declarations, the subject taxonomy, and
the partner-scoped `mes/` routes, which a partner key gates and which no
live check ran. `bibliofabric.mesh` covers the MeSH RDF API: descriptor,
qualifier, term, and pair lookups, descriptor details, JSON-LD records by
id, and the SPARQL endpoint. `bibliofabric.lobidgnd` covers the Lobid-GND
API: authority search with offset paging, record lookups, suggestions,
JSONL bulk download, and the reconciliation service.
`bibliofabric.identifiersdotorg` covers the Identifiers.org resolution and
registry APIs: compact identifier resolution, reverse resolution, the
namespace, resource, institution, and location registries, and the resolver
dataset snapshot. `bibliofabric.hkdir` covers the
DBH kanalregister API: the publication-channel tables 850 to 853, one query
per request, and `download_csv()` streams each whole table.
`bibliofabric.signposting` resolves the FAIR signposting of a landing page
or a DOI: typed links with their attributes and RFC 9264 link set
documents. `bibliofabric.jufo` covers the JUFO publication channel API v1.1:
channel search by name, ISSN, ISBN prefix, and abbreviation, channel records
with level history, and `iter_dump_records()` for the nightly
`massa.json.zip` dump; `client.v2` covers the v2.0 search and channel
records. `bibliofabric.pubmed` covers the NCBI E-utilities:
PubMed uid search, document summaries, full XML records, cross-database
links, and database metadata. `bibliofabric.re3data` covers the re3data API
v40: repository search with the schema 4.0 filters and full repository
descriptions. `bibliofabric.viaf` covers VIAF: authority cluster lookups by
id, LCCN, and source id, CQL search in the full and BriefVIAF schemas, the
SRU explain answer, and AutoSuggest. `bibliofabric.nasads` covers the NASA
ADS API: Solr search with cursor paging, bibcode bigquery, query
tokenization, text exports, metrics, library reads, and stored-query
reads; no live check ran. `bibliofabric.base`
covers the BASE search interface: SOLR document search with facets, field
projection, and offset paging, record lookup by `dcdocid`, and the
repository directory with profiles; no live check ran.
`bibliofabric.openlibrary` covers the Open Library read API: work, author,
and subject search, records by OLID, ISBN lookups, subject pages, and cover
URLs and downloads. One Wave 2 candidate
in the lists above has no client of its own: OpenDOAR, whose repository
directory ships through `bibliofabric.openpolicyfinder`. See
[Deferred work](deferred.md).

### Phase 3: canonical entity fusion MVP

Build the fusion library (`bibliocanon`) above `bibliofabric` and the Wave 1
clients. bibliocanon and its dashboard live in their own repository,
`utsmok/bibliocanon`, which holds their design notes. The original plan:

- Ten first-class canonical Pydantic models (`Work`, `Person`, `Organization`,
  `Venue`, `Publisher`, `Funder`, `Grant`, `Dataset`, `Software`, `Concept`).
- `Claim`-based per-field provenance, Union-Find PID equivalence clustering,
  declarative `FusionPolicy` with license gating (`commercial_safe=True`).
- Hybrid Waterfall + Scatter-Gather DAG planner with single-flight coalescing
  and per-source circuit breakers.
- SQLite OLTP + DuckDB OLAP local store, bulk snapshot loaders (ROR, DOAJ,
  Retraction Watch CSV, SPDX, CRediT), and lossy exporters (CSL-JSON, BibTeX,
  Schema.org JSON-LD, MLCommons Croissant, RIS, Parquet).

This repository ships no fusion code. bibliocanon is developed in its own
repository and published on PyPI as `bibliocanon`.

Two pieces of that plan moved into `bibliofabric` in December 2026, because
they read the output of a single client and need no fusion. The core
package `bibliofabric.export` writes BibTeX, RIS, Web of Science tagged
plaintext, and the bibliometrix data frame layout from the work models of
any client, and writes journals as BibTeX and RIS for shortlists. That
covers bibliometrix and Biblioshiny, VOSviewer, pybibx,
litstudy, and Zotero. The writers are lossy, and the
[export page](../bibliofabric/export.md) lists what each format drops.
The Retraction Watch CSV loader ships in `bibliofabric.crossref`. The
other exporters (CSL-JSON, Schema.org JSON-LD, Croissant, Parquet) and the
remaining snapshot loaders stay with bibliocanon.

### Content batch after the waves

The content batch adds six clients that the fetchers of full text and
supplementary files needed: PubMed Central (the ID Converter and the Open
Access Subset Open Data bucket), Mendeley Data, Internet Archive Scholar (the
fatcat catalog and its Wayback Machine captures), PANGAEA (data set landings,
downloads, search, and OAI-PMH), Science Data Bank (scidb.cn), and DSpace 7
(items and files of one installation, named by `base_url`). The [client
roster](wave-1-libraries.md) lists what each one covers.

### Later optional waves

Four dump loaders wait for a later optional wave: the OpenCitations database
dumps, the ORCID public data file, the Europe PMC full-text corpus and
supplementary files, and the arXiv request-pays S3 buckets. The rule and the
reasons sit in [Deferred work](deferred.md#dump-loaders).

### Restricted, commercial and do-not-build list

The bans below cover deprecated endpoints, closed portals, and services that
require paid or contracted credentials. A restrictive license on a source's
data is not a blocker: `bibliofabric` ships an interface and never
redistributes data, so a client for an NC-licensed source infringes nothing.

The do-not-build ban covers sunset and deprecated services: Crossref Event
Data (sunset April 23, 2026), ROR v1 (sunset late 2025), Sherpa v2
(`v2.sherpa.ac.uk`, retired July 2026), OpenCitations
`COCI`/`POCI`/`/index/v1`, Unpaywall (deprecated; `/v2/search` retired
September 2026 and OpenAlex replaces its OA status data, so no client is
planned), and DOAJ v1 to v3.

The no-scraping ban covers closed services without a public API: ResearchGate,
Loop (Frontiers), DFG GEPRIS (consume via OpenAIRE/Crossref), and Ringgold
Identify (resolve legacy IDs passively via Wikidata/ORCID/ISNI crosswalks).

Proprietary and restricted-ToS services stay optional user-credentialed
plugins: Lens.org, Dimensions, Scite, Altmetric, PlumX, PubPeer,
OpenSyllabus, Elsevier Scopus/ScienceDirect, Springer Nature, IEEE Xplore,
Wiley TDM, ACM DL, WorldCat v2, ISBNdb, OpenCorporates (ODbL and a 50 per
day free cap), and Google Books.

Latindex, Scimago (SJR), CWTS Journal Indicators, and MIAR have no live REST
API; keep them as periodic local tables.

## Roadmap guides

- [Works, citations, preprints, data, and OA catalog](api-landscape-works.md):
  structured catalog of scholarly work, citation, preprint, repository, data,
  software, integrity, and protocol APIs.
- [Authority registries, organizations, venues, funders, and taxonomies](api-landscape-registries.md):
  structured catalog of researcher, organization, venue, funder, PID, and
  controlled-vocabulary APIs.
- [Wave 1 client specs and core enablers](wave-1-clients.md): starter
  implementation specs for the 11 Wave 1 clients and the 6 `bibliofabric` core
  additions.
- [Client roster](wave-1-libraries.md): the sixty-five clients with their
  subpackage names and what each covers.
- [Deferred work](deferred.md): everything the clients left out, with the
  reason and the condition that unblocks it.
- [Building a client on `bibliofabric`](../bibliofabric/writing-a-client.md):
  practical guide to writing, testing, and shipping a new client in this
  repository.
