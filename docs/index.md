---
title: bibliofabric
---

# bibliofabric

`bibliofabric` is one Python package with sixty-five clients for scholarly
metadata APIs. A client fetches records from one source as typed models, with
plain Python calls. Every client comes in an async version and a sync version
that share the same methods.

```bash
uv add bibliofabric
```

```python
from bibliofabric.crossref import CrossrefSyncClient

with CrossrefSyncClient() as client:
    work = client.works.get("10.1038/nature12373")
    print(work.primary_title)
```

The script prints `Nanometre-scale thermometry in a living cell`. The
[Quick start](quickstart.md) walks through this example and then search,
paging, the async client, and error handling.

## Pick a client

Each client is a subpackage of `bibliofabric`, named after its source. Most
clients need no key to start. Where a key exists, the table names the variable
that holds it, and the client's quick start says what the key changes.

| Client | Import | What you get | Key |
|---|---|---|---|
| [OpenAlex](openalex/index.md) | `bibliofabric.openalex` | works, authors, sources, institutions, topics, funders, and the citation graph | free key recommended, `OPENALEX_API_KEY` |
| [OpenAIRE](openaire/index.md) | `bibliofabric.openaire` | research products, projects, organizations, data sources, persons, and links between publications and data | none, `OPENAIRE_CLIENT_ID` and `OPENAIRE_CLIENT_SECRET` for a larger quota |
| [Crossref](crossref/index.md) | `bibliofabric.crossref` | works, journals, funders, members, prefixes, licenses, and the beta data citation index | none, `CROSSREF_MAILTO` for the faster pool |
| [ROR](ror/index.md) | `bibliofabric.ror` | research organizations and funders, with search and bulk data dumps | none |
| [Zenodo](zenodo/index.md) | `bibliofabric.zenodo` | records, files, communities, vocabularies, and OAI-PMH harvesting | none, `ZENODO_API_TOKEN` for private records |
| [DataCite](datacite/index.md) | `bibliofabric.datacite` | DOIs, clients, providers, repositories, prefixes, events, and GraphQL | none |
| [OpenCitations](opencitations/index.md) | `bibliofabric.opencitations` | citation links between DOI-identified publications, and their metadata | none |
| [DOI](doi/index.md) | `bibliofabric.doi` | the registration agency of a DOI, metadata as CSL, DataCite, or Schema.org, and Handle records | none |
| [Semantic Scholar](semanticscholar/index.md) | `bibliofabric.semanticscholar` | papers, authors, citations, references, recommendations, datasets, snippets, and patents | key recommended, `SEMANTICSCHOLAR_API_KEY` |
| [ORCID](orcid/index.md) | `bibliofabric.orcid` | researcher records with works, employment, education, and peer reviews | none, `ORCID_ACCESS_TOKEN` for a larger quota |
| [Europe PMC](europepmc/index.md) | `bibliofabric.europepmc` | articles, full text, citations, references, annotations, grants, and preprints | none |
| [Wikidata](wikidata/index.md) | `bibliofabric.wikidata` | entities, claims, search, site links, lexemes, and SPARQL | none |
| [DOAJ](doaj/index.md) | `bibliofabric.doaj` | open access journals and articles | none |
| [ISSN Portal](issn/index.md) | `bibliofabric.issn` | ISSN records and title word abbreviations | none |
| [arXiv](arxiv/index.md) | `bibliofabric.arxiv` | preprints by query with paging, plus OAI-PMH harvesting via `client.oai` | none |
| [bioRxiv and medRxiv](rxiv/index.md) | `bibliofabric.rxiv` | preprints, their versions, the articles they became, funders, and usage statistics | none |
| [ClinicalTrials.gov](clinicaltrials/index.md) | `bibliofabric.clinicaltrials` | clinical studies with protocol and results data, metadata, search areas, and stats | none |
| [INSPIRE-HEP](inspirehep/index.md) | `bibliofabric.inspirehep` | high-energy physics literature, authors, institutions, journals, jobs, seminars, conferences, experiments, and data, with DOI, arXiv, and ORCID lookups, citation formats, and citing records | none |
| [HAL](hal/index.md) | `bibliofabric.hal` | documents by query or identifier, portal-scoped searches, and the structures, journals, authors, domains, instances, projects, metadata, and document type tables | none |
| [DBLP](dblp/index.md) | `bibliofabric.dblp` | publication, author, and venue search plus per-record XML pages | none |
| [GLEIF](gleif/index.md) | `bibliofabric.gleif` | LEI records, parent and child relations, ISIN mappings, issuers, code lists, and CSV export | none |
| [Dryad](dryad/index.md) | `bibliofabric.dryad` | datasets, versions, files, digest lookup, reports, and downloads | none, `DRYAD_CLIENT_ID` and `DRYAD_CLIENT_SECRET` for downloads |
| [Figshare](figshare/index.md) | `bibliofabric.figshare` | articles, collections, projects, categories, licenses, item types, and downloads | none, `FIGSHARE_API_TOKEN` for private records |
| [NIH RePORTER](nihreporter/index.md) | `bibliofabric.nihreporter` | NIH-funded projects with principal investigators, organizations, and award amounts, and the publications linked to them | none |
| [Dataverse](dataverse/index.md) | `bibliofabric.dataverse` | search, collections, datasets with versions and files, downloads, metadata blocks, server info, and metrics, against every Dataverse installation through `base_url` | optional `DATAVERSE_API_KEY` |
| [Software Heritage](softwareheritage/index.md) | `bibliofabric.softwareheritage` | origins, visits, snapshots, the revision and directory graph, contents, the known and resolve lookups, vault and save request reads, provenance, and origin metadata | none |
| [Open Policy Finder](openpolicyfinder/index.md) | `bibliofabric.openpolicyfinder` | funder, funder group, publisher, policy, journal, and OpenDOAR repository records, plus the CSV id directory | key required, `OPENPOLICYFINDER_API_KEY` |
| [OSF Preprints](osfpreprints/index.md) | `bibliofabric.osfpreprints` | preprints, files, citations, versions, contributors, subjects, and the provider network with licenses, styles, and taxonomies | none, `OSFPREPRINTS_API_KEY` for private reads |
| [UKRI Gateway to Research](ukrigtr/index.md) | `bibliofabric.ukrigtr` | awards, people, organisations, and outcomes of UKRI-funded research (GTR-3) | none |
| [CORE](core/index.md) | `bibliofabric.core` | works, outputs, journals, data providers, search (GET and POST), aggregates, discovery, recommendations, and full text downloads | none, `CORE_API_KEY` raises the quota |
| [RAiD](raid/index.md) | `bibliofabric.raid` | open-access research project identifiers: search, lookup, prefix listings, and the service point directory | none |
| [NSF Award Search](nsfawards/index.md) | `bibliofabric.nsfawards` | award search with filters, award records by id, project outcomes, facet buckets, the v2 lookup vocabularies, and the fiscal-year export files | none |
| [Mir@bel](mirabel/index.md) | `bibliofabric.mirabel` | journal titles and histories, publishers, online-access declarations, the subject taxonomy, and the partner routes under `mes/` | partner key, `MIRABEL_PARTNER_KEY`, for the `mes/` routes |
| [MeSH](mesh/index.md) | `bibliofabric.mesh` | descriptor, qualifier, term, and pair lookups, JSON-LD records by id, and SPARQL | none |
| [Lobid-GND](lobidgnd/index.md) | `bibliofabric.lobidgnd` | GND authority records: search, record lookup, suggest, JSONL bulk download, and reconciliation | none |
| [Identifiers.org](identifiersdotorg/index.md) | `bibliofabric.identifiersdotorg` | compact identifier resolution, reverse resolution, and the namespace registry | none |
| [HK-dir kanalregister](hkdir/index.md) | `bibliofabric.hkdir` | publication-channel publishers, journals, and their levels per year (DBH tables 850 to 853) | none |
| [Signposting](signposting/index.md) | `bibliofabric.signposting` | the FAIR signposting of a landing page or DOI: cite-as, author, describedby, license, item, and type links, plus RFC 9264 link set documents | none |
| [JUFO](jufo/index.md) | `bibliofabric.jufo` | Publication Forum channels: journals and series, book publishers by ISBN prefix, and conferences, with lookups by ISSN, ISBN prefix, name, abbreviation, and JUFO id, plus the nightly full-corpus dump through `iter_dump_records()` and the paged full-record v2 search under `client.v2` | none |
| [PubMed](pubmed/index.md) | `bibliofabric.pubmed` | PubMed uid search, document summaries, full records, cross-database links, and database metadata through the NCBI E-utilities | none; optional `PUBMED_API_KEY` |
| [re3data](re3data/index.md) | `bibliofabric.re3data` | filtered repository search (schema 4.0) and full repository descriptions | none |
| [VIAF](viaf/index.md) | `bibliofabric.viaf` | authority clusters by id, LCCN, or source id, CQL search in full and BriefVIAF schemas, and AutoSuggest | none |
| [NASA ADS](nasads/index.md) | `bibliofabric.nasads` | Solr search over the astronomy and physics literature with bibcode bigquery, query tokenization, and BibTeX, AASTeX, RIS, and XML exports | token required, `NASADS_API_TOKEN` |
| [BASE](base/index.md) | `bibliofabric.base` | documents by SOLR query with facets, field projection, and offset paging, plus the repository directory and per-repository profiles | IP whitelist or `BASE_API_KEY` |
| [Open Library](openlibrary/index.md) | `bibliofabric.openlibrary` | works, editions, authors, and subjects with search, ISBN lookups, subject pages, and cover URLs and downloads | none, `OPENLIBRARY_MAILTO` for the faster tier |
| [OpenAPC](openapc/index.md) | `bibliofabric.openapc` | versioned release archive on Zenodo: release list, pins, downloads, and the five harvest CSVs | none |
| [JCT](jct/index.md) | `bibliofabric.jct` | the Journal Checker Tool's CC0 transformative agreements: the agreement index and the per-agreement journal and institution sheets, with verbatim typed rows and raw bytes for landing | none |
| [Open Textbook Library](opentextbooklibrary/index.md) | `bibliofabric.opentextbooklibrary` | openly licensed textbooks with instructor reviews, subjects, filters, and per-title MARC records | none |
| [iCite](icite/index.md) | `bibliofabric.icite` | PubMed biomedicine records with citation metrics (Relative Citation Ratio, APT, NIH percentile, citing and cited PMIDs) | none |
| [OLS](ols/index.md) | `bibliofabric.ols` | EBI Ontology Lookup Service 4 term search, autocomplete select, and single-term reads with synonyms across 200+ life-science ontologies | none |
| [DOAB](doab/index.md) | `bibliofabric.doab` | OA books and chapters: REST search, reads by handle, and OAI-PMH harvesting | none, `DOAB_APIKEY` for callers the REST gate allows |
| [OAPEN Library](oapen/index.md) | `bibliofabric.oapen` | OA books and chapters (also Big Ten Open Books): REST search, reads by handle, and OAI-PMH harvesting | none |
| [OpenStax](openstax/index.md) | `bibliofabric.openstax` | the public CMS book catalog: about 130 open textbooks with search, filters, field selection, and records by id and slug | none |
| [PubTator 3](pubtator/index.md) | `bibliofabric.pubtator` | NCBI text-mined entity annotations by PMID with BioC JSON, PubTator-plaintext, and BioC XML exports, publication search over the annotated corpus, entity autocomplete, and typed entity relations | none |
| [NSSD](nssd/index.md) | `bibliofabric.nssd` | Chinese social sciences and humanities articles with coded search expressions, abstracts, keywords, and subject terms | none |
| [Yiigle](yiigle/index.md) | `bibliofabric.yiigle` | Chinese Medical Association journals: search with facets, article metadata, DOIs, and citation counts | none, subscription for full text |
| [Wanfang](wanfang/index.md) | `bibliofabric.wanfang` | Wanfang Data journal articles, theses, and conference papers: PQ search, document details, citation counts, and funding | key required, `WANFANG_API_KEY` |
| [OA Forward](oaforward/index.md) | `bibliofabric.oaforward` | the Registry of Open Publishing Agreements: typed rows of the public CSV export, raw bytes, and downloads | none |
| [Thoth](thoth/index.md) | `bibliofabric.thoth` | open-access book metadata: work, book, and publisher searches, DOI and UUID lookups, and raw GraphQL queries | none |
| [PubMed Central (PMC)](pmc/index.md) | `bibliofabric.pmc` | the PMC ID Converter (200 ids a request) and the per-record routes of the Open Access Subset Open Data bucket: versions, objects, manifests, downloads with an md5 check | none |
| [Mendeley Data](mendeleydata/index.md) | `bibliofabric.mendeleydata` | datasets by id or DOI, versions, files, folders, snapshots, metrics, and the OAI-PMH list route of the public API | none |
| [Internet Archive Scholar](internetarchivescholar/index.md) | `bibliofabric.internetarchivescholar` | releases, works, containers, creators, and files of the fatcat catalog by DOI, PMID, or id, the archived copy of a paper in the Wayback Machine, and a paced download of that copy | none |
| [PANGAEA](pangaea/index.md) | `bibliofabric.pangaea` | the DOI landing of every dataset (a schema.org JSON-LD record, text, BibTeX, and RIS citations, textfile and zip downloads), the search index behind the PANGAEA search engine, and the OAI-PMH provider | none; optional `PANGAEA_TOKEN` |
| [Science Data Bank](sciencedatabank/index.md) | `bibliofabric.sciencedatabank` | DOI resolution through DataCite, file tree listings with md5 and size, and verified single-file downloads | none |
| [DSpace 7](dspace/index.md) | `bibliofabric.dspace` | items of a DSpace 7 installation by handle, DOI, or UUID, the bitstreams of the ORIGINAL bundle over every page, and streamed downloads with an optional checksum check | none; `DSPACE_BASE_URL` names the installation |

## What every client does the same way

Every client shares one set of methods, so you learn them once. `get()`
fetches one record. `search()` returns one page, and `iterate()`, `collect()`,
`first()`, and `count()` work with the whole result set. `batch_get()` fetches
many records at once. Clients read their settings from environment variables,
accept identifiers such as DOIs in several forms, raise typed exceptions, and
retry after a rate limit on their own.

[What every client gives you](guide/index.md) explains each of these with
examples. The pages of a client then cover only what that source does
differently.

## More

- [Example scripts](guide/examples.md) lists a runnable script for every
  client.
- [Under the hood](bibliofabric/index.md) describes the core library, for
  when you build a client for a source that isn't covered.
- [Migrating](migration.md) covers the move from `aireloom`, `aletheca`, or
  `stavrophora`.
- [Roadmap](roadmap/index.md) lists the planned clients and what each client
  leaves out.
