---
title: "Client roster"
---

# Client roster

`bibliofabric` ships sixty-five clients, one subpackage per source. The first
three were separate packages until 0.9.0; the other fifty-six were built in
Wave 1 (eleven clients), Wave 2 (thirty-three clients), a follow-up wave of
eight (Open Textbook Library, iCite, DOAB, OAPEN Library, OpenStax,
PubTator 3, Thoth, and the OA Forward Registry), three Chinese regional
sources (NSSD, Yiigle, and Wanfang), and one ontology service (OLS), and
ship for the first time. Each client
covers every public read
endpoint of its upstream API and models every field the API returns.
Write endpoints are out of scope for all
of them, and the [deferred list](deferred.md) records what else each one
leaves out.

A content batch built for the fetchers of full text and supplementary files
adds six more: PubMed Central (the ID Converter and the Open Access Subset
Open Data bucket), Mendeley Data, Internet Archive Scholar (the fatcat catalog
and its Wayback Machine captures), PANGAEA (data set landings, downloads,
search, and OAI-PMH), Science Data Bank (scidb.cn), and DSpace 7 (items and
files of one installation, named by `base_url`).

## Roster

| Source | Subpackage | Covers | Upstream docs |
|---|---|---|---|
| OpenAlex | `bibliofabric.openalex` | Works, authors, sources, institutions, topics, keywords, publishers, funders, awards, locations, links | [Documentation](https://docs.openalex.org/) |
| OpenAIRE | `bibliofabric.openaire` | Research products, projects, organizations, data sources, persons, links, Scholix | [Graph API](https://graph.openaire.eu/) |
| Crossref | `bibliofabric.crossref` | Works, journals, funders, members, types, prefixes, licenses, beta data citations | [REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) |
| ROR | `bibliofabric.ror` | Organization records, search, filters, affiliation matching, registry dumps on Zenodo | [REST API](https://ror.readme.io/docs/rest-api) |
| Zenodo | `bibliofabric.zenodo` | Record search, record versions, files and downloads, communities, vocabularies, OAI-PMH harvesting | [REST API](https://developers.zenodo.org/) |
| DataCite | `bibliofabric.datacite` | DOIs, activities, clients, providers, repositories, prefixes, events, GraphQL queries | [REST API](https://datacite.readme.io/docs/datacite-rest-api-guide) |
| OpenCitations | `bibliofabric.opencitations` | Citation links, references, citation counts, and metadata | [API documentation](https://opencitations.github.io/) |
| DOI | `bibliofabric.doi` | Registration agency lookup, metadata by media type, handle records | [DOI resolution documentation](https://www.doi.org/the-identifier/resources/factsheets/doi-resolution-documentation) |
| Semantic Scholar | `bibliofabric.semanticscholar` | Papers, authors, citations, references, search, batch lookup, recommendations, patents, snippets, and dataset releases | [API docs](https://api.semanticscholar.org/api-docs/) |
| ORCID | `bibliofabric.orcid` | Researcher records, person sections, activities, and both public search routes | [Public API guide](https://info.orcid.org/documentation/integration-guide/public-api/) |
| Europe PMC | `bibliofabric.europepmc` | Literature search, article records, full text, references, citations, data links, evaluations, annotations, grants, profiles, and preprints | [Web services](https://europepmc.org/RestfulWebService) |
| Wikidata | `bibliofabric.wikidata` | Entities, claims, sitelinks, lexemes, search, entity data in RDF formats, utility modules, and SPARQL | [Action API](https://www.wikidata.org/w/api.php?action=help&modules=wbgetentities) |
| DOAJ | `bibliofabric.doaj` | Journal and article search, journal and article records | [API v4 docs](https://doaj.org/api/v4/docs) |
| ISSN Portal | `bibliofabric.issn` | ISSN and ISSN-L records as JSON-LD, the free search, and the Title Word Abbreviation list | [ISSN Portal](https://portal.issn.org/) |
| arXiv | `bibliofabric.arxiv` | Search queries and lookups by id through the query route, Atom feeds parsed into Pydantic models | [API](https://info.arxiv.org/help/api/) |
| bioRxiv and medRxiv | `bibliofabric.rxiv` | Preprint metadata by DOI and by date range, links from preprints to the articles they became, preprints by funder, content and usage statistics | [API](https://api.biorxiv.org/) |
| ClinicalTrials.gov | `bibliofabric.clinicaltrials` | Study search, get, batch, CSV download, metadata, search areas, enums, stats | [API v2](https://clinicaltrials.gov/data-api/api) |
| INSPIRE-HEP | `bibliofabric.inspirehep` | Literature, authors, institutions, journals, jobs, seminars, conferences, experiments, and data records, with DOI, arXiv, and ORCID lookups, citing records, and formatted citations | [REST API docs](https://github.com/inspirehep/rest-api-doc) |
| HAL | `bibliofabric.hal` | Document search, lookups by docid, HAL id, DOI, or URL, portal and collection searches, referentials | [API](https://api.archives-ouvertes.fr/docs) |
| DBLP | `bibliofabric.dblp` | Publication, author, and venue search, completions, record pages; every DBLP host fronts the client with an Anubis challenge that the client does not solve | [Search API](https://dblp.org/faq/How+to+use+the+dblp+search+API.html) |
| GLEIF | `bibliofabric.gleif` | LEI record search, lookups, batch reads, parent and child relationships, ISIN mappings, field modifications, autocompletions, registry code lists, and CSV, XLSX, and JSON export | [API documentation](https://www.gleif.org/en/lei-data/gleif-api) |
| Dryad | `bibliofabric.dryad` | Dataset search, records, versions, files, digest lookup, reports, and downloads | [REST API](https://datadryad.org/api/v2/docs/) |
| Figshare | `bibliofabric.figshare` | Article, collection, and project search, records, versions, files, downloads, and the category, license, and item type vocabularies | [API docs](https://docs.figshare.com/) |
| NIH RePORTER | `bibliofabric.nihreporter` | Project and publication searches with criteria, counts, batch reads, and award fields | [API docs](https://api.reporter.nih.gov/) |
| Dataverse | `bibliofabric.dataverse` | Search, collections, datasets with versions and files, downloads, metadata blocks, server info, and metrics, against every installation through `base_url` | [API docs](https://guides.dataverse.org/en/latest/api/) |
| Software Heritage | `bibliofabric.softwareheritage` | Origins, visits, snapshots, the revision and directory graph, contents, vault and save request reads, provenance, and origin metadata | [Web API docs](https://archive.softwareheritage.org/api/1/) |
| Open Policy Finder | `bibliofabric.openpolicyfinder` | Funder, funder group, publisher, policy, journal, and OpenDOAR repository records, plus the CSV id directory; every route needs an API key, and no live check ran | [API docs](https://openpolicyfinder.jisc.ac.uk/help/developers) |
| OSF Preprints | `bibliofabric.osfpreprints` | Preprint search, records, files, citations, versions, contributors, and subjects, and the provider network with its licenses, citation styles, subjects, and taxonomies | [API docs](https://developer.osf.io/) |
| Gateway to Research | `bibliofabric.ukrigtr` | GTR-3 award, person, organisation, and outcome search and records, award outcomes, and dataset metadata under `client.v3` (the retired GTR-2 modules were removed in 0.24.0) | [OpenAPI document](https://gtr.ukri.org/openapi.yaml) |
| CORE | `bibliofabric.core` | Works, outputs, journals, and data providers with the GET and POST search routes, aggregates, per-record stats, discovery, recommendations, and full text downloads; no live check ran | [API docs](https://api.core.ac.uk/docs/v3) |
| RAiD | `bibliofabric.raid` | RAiD search with cursor paging and the `updatedSince`/`createdSince` sync windows, lookups by handle, prefix listings, and the service point directory | [API docs](https://docs.api.raid.org/) |
| NSF Award Search | `bibliofabric.nsfawards` | Award search with filters, award records by id and their project outcomes, facet buckets, the v2 lookup vocabularies, and the fiscal-year export files | [Award API](https://resources.research.gov/common/webapi/awardapisearch-v1.htm) |
| Mir@bel | `bibliofabric.mirabel` | Journal titles and histories, publishers, online-access declarations, the subject taxonomy, and the partner routes under `mes/` | [API](https://reseau-mirabel.info/site/api) |
| MeSH | `bibliofabric.mesh` | Descriptor, qualifier, term, and pair lookups, descriptor details, JSON-LD records by id, and the SPARQL endpoint | [MeSH RDF](https://hhs.github.io/meshrdf/) |
| Lobid-GND | `bibliofabric.lobidgnd` | Authority search with offset paging, record lookups, suggestions, JSONL bulk download, and the reconciliation service | [GND API](https://lobid.org/gnd/api) |
| Identifiers.org | `bibliofabric.identifiersdotorg` | Compact identifier resolution, reverse resolution, the namespace, resource, institution, and location registries, and the resolver dataset snapshot | [Documentation](https://docs.identifiers.org/) |
| HK-dir kanalregister | `bibliofabric.hkdir` | The DBH publication-channel tables 850 to 853 (publishers, journals, and their levels per year) with one query per request and whole-table bulk CSV downloads | [DBH API documentation](https://dbh.hkdir.no/static/files/dokumenter/api/api_dokumentasjon.pdf) |
| Signposting | `bibliofabric.signposting` | The FAIR signposting of a landing page or DOI: typed links with attributes and RFC 9264 link set documents | [Signposting](https://signposting.org) |
| JUFO | `bibliofabric.jufo` | Publication channel search by name, ISSN, ISBN prefix, and abbreviation, channel records with level history, and the nightly `massa.json.zip` dump through `iter_dump_records()` | [REST API wiki](https://wiki.eduuni.fi/spaces/cscvirtajtp/pages/48922203/Julkaisukanavatietokannan+REST-rajapinta) |
| PubMed | `bibliofabric.pubmed` | PubMed uid search, document summaries, full XML records, cross-database links, and database metadata through the NCBI E-utilities | [E-utilities documentation](https://www.ncbi.nlm.nih.gov/books/NBK25501/) |
| re3data | `bibliofabric.re3data` | Repository search with the schema 4.0 filters (countries, subjects, types) and full repository descriptions by re3data id | [API documentation](https://www.re3data.org/api/doc) |
| VIAF | `bibliofabric.viaf` | Authority cluster lookups by id, LCCN, and source id, CQL search in the full and BriefVIAF schemas, the SRU explain answer, and AutoSuggest | [VIAF API](https://developer.api.oclc.org/viaf-api) |
| NASA ADS | `bibliofabric.nasads` | Solr search with cursor paging, bibcode bigquery, query tokenization, and BibTeX, AASTeX, RIS, and XML exports; no live check ran | [API documentation](https://adsabs.github.io/help/api/) |
| BASE | `bibliofabric.base` | SOLR document search with facets, field projection, and offset paging, record lookup by `dcdocid`, and the repository directory with per-repository profiles; no live check ran | [Developer documentation](https://www.base-search.net/about/en/about_develop.php) |
| Open Library | `bibliofabric.openlibrary` | Work, edition, author, and subject records, the works, authors, and subjects search index, ISBN lookups, subject pages, and cover URL builders with downloads | [Developer documentation](https://openlibrary.org/developers/api) |
| OpenAPC | `bibliofabric.openapc` | The release list of the Zenodo record family, the newest or a pinned release, release archive downloads, and the five harvest CSVs (APC, TA, contracts, additional costs, BPC) as bytes or rows | [Zenodo REST API](https://developers.zenodo.org/) |
| JCT | `bibliofabric.jct` | The Journal Checker Tool's CC0 transformative agreements: the index of current agreements with their relationship groups, and the per-agreement journal and institution sheets, with the documented JSON compliance routes left unwrapped | [Transformative Agreements public data](https://journalcheckertool.org/transformative-agreements/) |
| Open Textbook Library | `bibliofabric.opentextbooklibrary` | Openly licensed textbook search, textbook records with instructor reviews and formats, the subject directory, per-title MARC records, and an export adapter | [Open Textbook Library](https://open.umn.edu/opentextbooks) |
| iCite | `bibliofabric.icite` | PubMed biomedicine records with citation metrics (RCR, APT, NIH percentile), citing and cited PMIDs, batch fetches by PMID | [iCite API](https://icite.od.nih.gov/api) |
| OLS | `bibliofabric.ols` | EBI Ontology Lookup Service 4 term search, autocomplete select, and single-term reads with synonyms | [OLS4](https://www.ebi.ac.uk/ols4/help) |
| DOAB | `bibliofabric.doab` | OA books and chapters: REST search, reads by handle, and OAI-PMH harvesting | [DOAB](https://directory.doabooks.org/) |
| OAPEN Library | `bibliofabric.oapen` | OA books and chapters (also Big Ten Open Books): REST search, reads by handle, and OAI-PMH harvesting | [OAPEN Library](https://library.oapen.org/) |
| OpenStax | `bibliofabric.openstax` | The public CMS book catalog of openstax.org: search with filters and field selection, records by id and slug, about 130 textbooks | [OpenStax](https://openstax.org/) |
| PubTator 3 | `bibliofabric.pubtator` | NCBI text-mined entity annotations by PMID (BioC JSON, plaintext, and BioC XML exports), publication search over the annotated corpus, entity autocomplete, and typed entity relations | [PubTator 3 API](https://www.ncbi.nlm.nih.gov/research/pubtator3-api) |
| NSSD | `bibliofabric.nssd` | Chinese social sciences and humanities articles: keyless POST search with field-coded search expressions, abstracts, keywords, and subject terms | [NSSD](https://www.ncpssd.cn/) |
| Yiigle | `bibliofabric.yiigle` | Chinese Medical Association journals: faceted search, article metadata, DOIs, and citation counts; full text needs a subscription | [Yiigle](https://www.yiigle.com/) |
| Wanfang | `bibliofabric.wanfang` | Wanfang Data journal articles, theses, and conference papers: mandatory PQ search, document details, citation counts, and funding, with the id batch in `Id:(a OR b)` groups of 50 | [Wanfang Data open platform](https://ai.wfdata.com/) |
| OA Forward | `bibliofabric.oaforward` | The OA Forward Registry of Open Publishing Agreements: the public CSV export read as typed rows, with raw bytes and downloads | [Registry of Open Publishing Agreements](https://oaforward.org/portfolio/registry-of-open-publishing-agreements/) |
| Thoth | `bibliofabric.thoth` | Thoth Open Metadata for open-access books: work, book, and publisher queries over GraphQL, DOI and UUID lookups, and raw GraphQL | [Thoth](https://thoth.pub/) |
| PubMed Central (PMC) | `bibliofabric.pmc` | the PMC ID Converter (200 ids a request) and the per-record routes of the Open Access Subset Open Data bucket: versions, objects, manifests, downloads with an md5 check | [ID Converter](https://pmc.ncbi.nlm.nih.gov/tools/id-converter-api/) and [Open Data](https://pmc.ncbi.nlm.nih.gov/tools/openftlist/) |
| Mendeley Data | `bibliofabric.mendeleydata` | datasets by id or DOI, versions, files, folders, snapshots, metrics, and the OAI-PMH list route of the public API | [Mendeley Data API](https://data.mendeley.com/api/docs/) and [OAI-PMH](https://data.mendeley.com/oai) |
| Internet Archive Scholar | `bibliofabric.internetarchivescholar` | releases, works, containers, creators, and files of the fatcat catalog by DOI, PMID, or id, the archived copy of a paper in the Wayback Machine, and a paced download of that copy | [fatcat API](https://scholar.archive.org/api/fatcat/v2/openapi.json) |
| PANGAEA | `bibliofabric.pangaea` | the DOI landing of every dataset (a schema.org JSON-LD record, text, BibTeX, and RIS citations, textfile and zip downloads), the search index behind the PANGAEA search engine, and the OAI-PMH provider | [Data Access and Reuse](https://wiki.pangaea.de/wiki/Data_Access_and_Reuse) |
| Science Data Bank | `bibliofabric.sciencedatabank` | DOI resolution through DataCite, file tree listings with md5 and size, and verified single-file downloads | [Science Data Bank](https://www.scidb.cn) |
| DSpace 7 | `bibliofabric.dspace` | items of a DSpace 7 installation by handle, DOI, or UUID, the bitstreams of the ORIGINAL bundle over every page, and streamed downloads with an optional checksum check | [DSpace 7 REST API](https://dspace.lyrasis.org/use-dspace7/rest-api/) |

## Naming

A client is named after its source, in three spellings: the subpackage in
lower case (`bibliofabric.ror`), the prefix of the class names in CapWords
(`RorClient`, `RorSettings`), and the prefix of the settings environment
variables in upper case (`ROR_MAX_CONCURRENCY`). The sync twin of
`RorClient` is `RorSyncClient`.

The rename table for the discontinued packages `aireloom`, `aletheca`, and
`stavrophora` is in the [migration guide](../migration.md).

## Client pages

- [OpenAlex](../openalex/index.md): [works](../openalex/usage/works.md), [authors](../openalex/usage/authors.md), [sources](../openalex/usage/sources.md), [institutions](../openalex/usage/institutions.md), [topics](../openalex/usage/topics.md), [keywords](../openalex/usage/keywords.md), [publishers](../openalex/usage/publishers.md), [funders](../openalex/usage/funders.md), [awards](../openalex/usage/awards.md), [locations](../openalex/usage/locations.md), [links](../openalex/usage/links.md), [upstream quirks and limits](../openalex/upstream-quirks.md), [API reference](../openalex/reference.md)
- [OpenAIRE](../openaire/index.md): [research products](../openaire/usage/research_products.md), [projects, organizations, data sources, persons](../openaire/usage/projects.md), [links](../openaire/usage/links.md), [Scholix](../openaire/usage/scholix.md), [upstream quirks and limits](../openaire/upstream-quirks.md), [API reference](../openaire/reference.md)
- [Crossref](../crossref/index.md): [works](../crossref/usage/works.md), [journals](../crossref/usage/journals.md), [funders](../crossref/usage/funders.md), [members](../crossref/usage/members.md), [types](../crossref/usage/types.md), [prefixes](../crossref/usage/prefixes.md), [licenses](../crossref/usage/licenses.md), [data citations](../crossref/usage/data-citations.md), [upstream quirks and limits](../crossref/upstream-quirks.md), [API reference](../crossref/reference.md)
- [ROR](../ror/index.md): [organizations](../ror/organizations.md), [data dumps](../ror/dumps.md), [upstream quirks](../ror/upstream-quirks.md), [API reference](../ror/reference.md)
- [Zenodo](../zenodo/index.md): [records](../zenodo/usage/records.md), [communities](../zenodo/usage/communities.md), [vocabularies](../zenodo/usage/vocabularies.md), [OAI-PMH](../zenodo/usage/oai.md), [upstream quirks](../zenodo/upstream-quirks.md), [API reference](../zenodo/reference.md)
- [DataCite](../datacite/index.md): [DOIs](../datacite/usage/dois.md), [clients](../datacite/usage/clients.md), [providers](../datacite/usage/providers.md), [repositories](../datacite/usage/repositories.md), [prefixes](../datacite/usage/prefixes.md), [events](../datacite/usage/events.md), [media and other account routes](../datacite/usage/media.md), [GraphQL](../datacite/usage/graphql.md), [upstream quirks](../datacite/upstream-quirks.md), [API reference](../datacite/reference.md)
- [OpenCitations](../opencitations/index.md): [Index API](../opencitations/index-api.md), [Meta API](../opencitations/meta-api.md), [upstream quirks](../opencitations/upstream-quirks.md), [API reference](../opencitations/reference.md)
- [DOI](../doi/index.md): [registration agencies](../doi/agencies.md), [handle records](../doi/handles.md), [metadata by media type](../doi/metadata.md), [upstream quirks](../doi/upstream-quirks.md), [API reference](../doi/reference.md)
- [Semantic Scholar](../semanticscholar/index.md): [papers](../semanticscholar/usage/papers.md), [authors](../semanticscholar/usage/authors.md), [recommendations](../semanticscholar/usage/recommendations.md), [datasets](../semanticscholar/usage/datasets.md), [snippets and patents](../semanticscholar/usage/other-routes.md), [upstream quirks](../semanticscholar/upstream-quirks.md), [API reference](../semanticscholar/reference.md)
- [ORCID](../orcid/index.md): [records](../orcid/usage/records.md), [person sections](../orcid/usage/person.md), [activities](../orcid/usage/activities.md), [search](../orcid/usage/search.md), [upstream quirks](../orcid/upstream-quirks.md), [API reference](../orcid/reference.md)
- [Europe PMC](../europepmc/index.md): [articles](../europepmc/articles.md), [annotations](../europepmc/annotations.md), [grants, profiles, and preprints](../europepmc/grants-profiles-preprints.md), [upstream quirks](../europepmc/upstream-quirks.md), [API reference](../europepmc/reference.md)
- [Wikidata](../wikidata/index.md): [entities](../wikidata/usage/entities.md), [search](../wikidata/usage/search.md), [claims and statements](../wikidata/usage/claims.md), [site links](../wikidata/usage/sitelinks.md), [lexemes](../wikidata/usage/lexemes.md), [SPARQL](../wikidata/usage/sparql.md), [utility modules](../wikidata/usage/utilities.md), [upstream quirks](../wikidata/upstream-quirks.md), [API reference](../wikidata/reference.md)
- [DOAJ](../doaj/index.md): [journals](../doaj/journals.md), [articles](../doaj/articles.md), [upstream quirks](../doaj/upstream-quirks.md), [API reference](../doaj/reference.md)
- [ISSN Portal](../issn/index.md): [records](../issn/records.md), [search](../issn/search.md), [Title Word Abbreviations](../issn/ltwa.md), [upstream quirks](../issn/upstream-quirks.md), [API reference](../issn/reference.md)
- [arXiv](../arxiv/index.md): [query](../arxiv/query.md), [upstream quirks](../arxiv/upstream-quirks.md), [API reference](../arxiv/reference.md)
- [bioRxiv and medRxiv](../rxiv/index.md): [preprint details](../rxiv/usage/details.md), [published versions](../rxiv/usage/published.md), [funders](../rxiv/usage/funders.md), [usage statistics](../rxiv/usage/statistics.md), [upstream quirks](../rxiv/upstream-quirks.md), [API reference](../rxiv/reference.md)
- [ClinicalTrials.gov](../clinicaltrials/index.md): [upstream quirks](../clinicaltrials/upstream-quirks.md), [API reference](../clinicaltrials/reference.md)
- [INSPIRE-HEP](../inspirehep/index.md): [upstream quirks](../inspirehep/upstream-quirks.md), [API reference](../inspirehep/reference.md)
- [HAL](../hal/index.md): [upstream quirks](../hal/upstream-quirks.md), [API reference](../hal/reference.md)
- [DBLP](../dblp/index.md): [publications](../dblp/publications.md), [authors](../dblp/authors.md), [venues](../dblp/venues.md), [upstream quirks](../dblp/upstream-quirks.md), [API reference](../dblp/reference.md)
- [GLEIF](../gleif/index.md): [upstream quirks](../gleif/upstream-quirks.md), [API reference](../gleif/reference.md)
- [Dryad](../dryad/index.md): [upstream quirks](../dryad/upstream-quirks.md), [API reference](../dryad/reference.md)
- [Figshare](../figshare/index.md): [upstream quirks](../figshare/upstream-quirks.md), [API reference](../figshare/reference.md)
- [NIH RePORTER](../nihreporter/index.md): [upstream quirks](../nihreporter/upstream-quirks.md), [API reference](../nihreporter/reference.md)
- [Dataverse](../dataverse/index.md): [upstream quirks](../dataverse/upstream-quirks.md), [API reference](../dataverse/reference.md)
- [Software Heritage](../softwareheritage/index.md): [upstream quirks](../softwareheritage/upstream-quirks.md), [API reference](../softwareheritage/reference.md)
- [Open Policy Finder](../openpolicyfinder/index.md): [upstream quirks](../openpolicyfinder/upstream-quirks.md), [API reference](../openpolicyfinder/reference.md)
- [OSF Preprints](../osfpreprints/index.md): [upstream quirks](../osfpreprints/upstream-quirks.md), [API reference](../osfpreprints/reference.md)
- [Gateway to Research](../ukrigtr/index.md): [upstream quirks](../ukrigtr/upstream-quirks.md), [API reference](../ukrigtr/reference.md)
- [CORE](../core/index.md): [upstream quirks](../core/upstream-quirks.md), [API reference](../core/reference.md)
- [RAiD](../raid/index.md): [upstream quirks](../raid/upstream-quirks.md), [API reference](../raid/reference.md)
- [NSF Award Search](../nsfawards/index.md): [upstream quirks](../nsfawards/upstream-quirks.md), [API reference](../nsfawards/reference.md)
- [Mir@bel](../mirabel/index.md): [upstream quirks](../mirabel/upstream-quirks.md), [API reference](../mirabel/reference.md)
- [MeSH](../mesh/index.md): [upstream quirks](../mesh/upstream-quirks.md), [API reference](../mesh/reference.md)
- [Lobid-GND](../lobidgnd/index.md): [upstream quirks](../lobidgnd/upstream-quirks.md), [API reference](../lobidgnd/reference.md)
- [Identifiers.org](../identifiersdotorg/index.md): [upstream quirks](../identifiersdotorg/upstream-quirks.md), [API reference](../identifiersdotorg/reference.md)
- [HK-dir kanalregister](../hkdir/index.md): [upstream quirks](../hkdir/upstream-quirks.md), [API reference](../hkdir/reference.md)
- [Signposting](../signposting/index.md): [upstream quirks](../signposting/upstream-quirks.md), [API reference](../signposting/reference.md)
- [JUFO](../jufo/index.md): [upstream quirks](../jufo/upstream-quirks.md), [API reference](../jufo/reference.md)
- [PubMed](../pubmed/index.md): [upstream quirks](../pubmed/upstream-quirks.md), [API reference](../pubmed/reference.md)
- [re3data](../re3data/index.md): [upstream quirks](../re3data/upstream-quirks.md), [API reference](../re3data/reference.md)
- [VIAF](../viaf/index.md): [upstream quirks](../viaf/upstream-quirks.md), [API reference](../viaf/reference.md)
- [NASA ADS](../nasads/index.md): [upstream quirks](../nasads/upstream-quirks.md), [API reference](../nasads/reference.md)
- [BASE](../base/index.md): [upstream quirks](../base/upstream-quirks.md), [API reference](../base/reference.md)
- [Open Library](../openlibrary/index.md): [upstream quirks](../openlibrary/upstream-quirks.md), [API reference](../openlibrary/reference.md)
- [OpenAPC](../openapc/index.md): [upstream quirks](../openapc/upstream-quirks.md), [API reference](../openapc/reference.md)
- [JCT](../jct/index.md): [upstream quirks](../jct/upstream-quirks.md), [API reference](../jct/reference.md)
- [Open Textbook Library](../opentextbooklibrary/index.md): [upstream quirks](../opentextbooklibrary/upstream-quirks.md), [API reference](../opentextbooklibrary/reference.md)
- [iCite](../icite/index.md): [publications](../icite/pubs.md), [upstream quirks](../icite/upstream-quirks.md), [API reference](../icite/reference.md)
- [OLS](../ols/index.md): [upstream quirks](../ols/upstream-quirks.md), [API reference](../ols/reference.md)
- [DOAB](../doab/index.md): [API reference](../doab/reference.md)
- [OAPEN Library](../oapen/index.md): [API reference](../oapen/reference.md)
- [OpenStax](../openstax/index.md): [upstream quirks](../openstax/upstream-quirks.md), [API reference](../openstax/reference.md)
- [PubTator 3](../pubtator/index.md): [upstream quirks](../pubtator/upstream-quirks.md), [API reference](../pubtator/reference.md)
- [NSSD](../nssd/index.md): [upstream quirks](../nssd/upstream-quirks.md), [API reference](../nssd/reference.md)
- [Yiigle](../yiigle/index.md): [upstream quirks](../yiigle/upstream-quirks.md), [API reference](../yiigle/reference.md)
- [Wanfang](../wanfang/index.md): [upstream quirks](../wanfang/upstream-quirks.md), [API reference](../wanfang/reference.md)
- [OA Forward](../oaforward/index.md): [upstream quirks](../oaforward/upstream-quirks.md), [API reference](../oaforward/reference.md)
- [Thoth](../thoth/index.md): [upstream quirks](../thoth/upstream-quirks.md), [API reference](../thoth/reference.md)
- [PubMed Central (PMC)](../pmc/index.md): [ID Converter](../pmc/id-converter.md), [Open Data bucket](../pmc/open-data.md), [upstream quirks](../pmc/upstream-quirks.md), [API reference](../pmc/reference.md)
- [Mendeley Data](../mendeleydata/index.md): [upstream quirks](../mendeleydata/upstream-quirks.md), [API reference](../mendeleydata/reference.md)
- [Internet Archive Scholar](../internetarchivescholar/index.md): [upstream quirks](../internetarchivescholar/upstream-quirks.md), [API reference](../internetarchivescholar/reference.md)
- [PANGAEA](../pangaea/index.md): [upstream quirks](../pangaea/upstream-quirks.md), [API reference](../pangaea/reference.md)
- [Science Data Bank](../sciencedatabank/index.md): [upstream quirks](../sciencedatabank/upstream-quirks.md), [API reference](../sciencedatabank/reference.md)
- [DSpace 7](../dspace/index.md): [upstream quirks](../dspace/upstream-quirks.md), [API reference](../dspace/reference.md)
