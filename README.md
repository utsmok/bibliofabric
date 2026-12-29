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
documentation at <https://utsmok.github.io/bibliofabric/> starts with a
[Quick start](https://utsmok.github.io/bibliofabric/quickstart/) that covers
search, paging, the async client, and error handling, then explains
[what every client gives you](https://utsmok.github.io/bibliofabric/guide/),
and ends with a quick start and a guide for every client.

## Clients

Each client is a subpackage of `bibliofabric`, named after its source. Most
clients need no key to start. Where a key exists, the table names the variable
that holds it, and the client's quick start says what the key changes.

| Client | Import | What you get | Key |
|---|---|---|---|
| [OpenAlex](https://utsmok.github.io/bibliofabric/openalex/) | `bibliofabric.openalex` | works, authors, sources, institutions, topics, funders, and the citation graph | free key recommended, `OPENALEX_API_KEY` |
| [OpenAIRE](https://utsmok.github.io/bibliofabric/openaire/) | `bibliofabric.openaire` | research products, projects, organizations, data sources, persons, and links between publications and data | none, `OPENAIRE_CLIENT_ID` and `OPENAIRE_CLIENT_SECRET` for a larger quota |
| [Crossref](https://utsmok.github.io/bibliofabric/crossref/) | `bibliofabric.crossref` | works, journals, funders, members, prefixes, licenses, and the beta data citation index | none, `CROSSREF_MAILTO` for the faster pool |
| [ROR](https://utsmok.github.io/bibliofabric/ror/) | `bibliofabric.ror` | research organizations and funders, with search and bulk data dumps | none |
| [Zenodo](https://utsmok.github.io/bibliofabric/zenodo/) | `bibliofabric.zenodo` | records, files, communities, vocabularies, and OAI-PMH harvesting | none, `ZENODO_API_TOKEN` for private records |
| [DataCite](https://utsmok.github.io/bibliofabric/datacite/) | `bibliofabric.datacite` | DOIs, clients, providers, repositories, prefixes, events, and GraphQL | none |
| [OpenCitations](https://utsmok.github.io/bibliofabric/opencitations/) | `bibliofabric.opencitations` | citation links between DOI-identified publications, and their metadata | none |
| [DOI](https://utsmok.github.io/bibliofabric/doi/) | `bibliofabric.doi` | the registration agency of a DOI, metadata as CSL, DataCite, or Schema.org, and Handle records | none |
| [Semantic Scholar](https://utsmok.github.io/bibliofabric/semanticscholar/) | `bibliofabric.semanticscholar` | papers, authors, citations, references, recommendations, datasets, snippets, and patents | key recommended, `SEMANTICSCHOLAR_API_KEY` |
| [ORCID](https://utsmok.github.io/bibliofabric/orcid/) | `bibliofabric.orcid` | researcher records with works, employment, education, and peer reviews | none, `ORCID_ACCESS_TOKEN` for a larger quota |
| [Europe PMC](https://utsmok.github.io/bibliofabric/europepmc/) | `bibliofabric.europepmc` | articles, full text, citations, references, annotations, grants, and preprints | none |
| [Wikidata](https://utsmok.github.io/bibliofabric/wikidata/) | `bibliofabric.wikidata` | entities, claims, search, site links, lexemes, and SPARQL | none |
| [DOAJ](https://utsmok.github.io/bibliofabric/doaj/) | `bibliofabric.doaj` | open access journals and articles | none |
| [ISSN Portal](https://utsmok.github.io/bibliofabric/issn/) | `bibliofabric.issn` | ISSN records and title word abbreviations | none |
| [arXiv](https://utsmok.github.io/bibliofabric/arxiv/) | `bibliofabric.arxiv` | preprints by query with paging, plus OAI-PMH harvesting via `client.oai` | none |
| [bioRxiv and medRxiv](https://utsmok.github.io/bibliofabric/rxiv/) | `bibliofabric.rxiv` | preprints, their versions, the articles they became, funders, and usage statistics | none |
| [ClinicalTrials.gov](https://utsmok.github.io/bibliofabric/clinicaltrials/) | `bibliofabric.clinicaltrials` | clinical studies with protocol and results data, metadata, search areas, and stats | none |
| [INSPIRE-HEP](https://utsmok.github.io/bibliofabric/inspirehep/) | `bibliofabric.inspirehep` | high-energy physics literature, authors, institutions, journals, jobs, seminars, conferences, experiments, and data, with DOI, arXiv, and ORCID lookups, citation formats, and citing records | none |
| [HAL](https://utsmok.github.io/bibliofabric/hal/) | `bibliofabric.hal` | documents by query or identifier, portal-scoped searches, and the structures, journals, authors, domains, instances, projects, metadata, and document type tables | none |
| [DBLP](https://utsmok.github.io/bibliofabric/dblp/) | `bibliofabric.dblp` | publication, author, and venue search plus per-record XML pages | none |
| [GLEIF](https://utsmok.github.io/bibliofabric/gleif/) | `bibliofabric.gleif` | LEI records, parent and child relations, ISIN mappings, issuers, code lists, and CSV export | none |
| [Dryad](https://utsmok.github.io/bibliofabric/dryad/) | `bibliofabric.dryad` | datasets, versions, files, digest lookup, reports, and downloads | none, `DRYAD_CLIENT_ID` and `DRYAD_CLIENT_SECRET` for downloads |
| [Figshare](https://utsmok.github.io/bibliofabric/figshare/) | `bibliofabric.figshare` | articles, collections, projects, categories, licenses, item types, and downloads | none, `FIGSHARE_API_TOKEN` for private records |
| [NIH RePORTER](https://utsmok.github.io/bibliofabric/nihreporter/) | `bibliofabric.nihreporter` | NIH-funded projects with principal investigators, organizations, and award amounts, and the publications linked to them | none |
| [Dataverse](https://utsmok.github.io/bibliofabric/dataverse/) | `bibliofabric.dataverse` | search, collections, datasets with versions and files, downloads, metadata blocks, server info, and metrics, against every Dataverse installation through `base_url` | optional `DATAVERSE_API_KEY` |
| [Software Heritage](https://utsmok.github.io/bibliofabric/softwareheritage/) | `bibliofabric.softwareheritage` | origins, visits, snapshots, the revision and directory graph, contents, the known and resolve lookups, vault and save request reads, provenance, and origin metadata | none |
| [Open Policy Finder](https://utsmok.github.io/bibliofabric/openpolicyfinder/) | `bibliofabric.openpolicyfinder` | funder, funder group, publisher, policy, journal, and OpenDOAR repository records, plus the CSV id directory | key required, `OPENPOLICYFINDER_API_KEY` |
| [OSF Preprints](https://utsmok.github.io/bibliofabric/osfpreprints/) | `bibliofabric.osfpreprints` | preprints, files, citations, versions, contributors, subjects, and the provider network with licenses, styles, and taxonomies | none, `OSFPREPRINTS_API_KEY` for private reads |
| [UKRI Gateway to Research](https://utsmok.github.io/bibliofabric/ukrigtr/) | `bibliofabric.ukrigtr` | projects, people, organisations, funds, and outcomes of UKRI-funded research | none |
| [CORE](https://utsmok.github.io/bibliofabric/core/) | `bibliofabric.core` | works, outputs, journals, data providers, search (GET and POST), aggregates, discovery, recommendations, and full text downloads | none, `CORE_API_KEY` raises the quota |
| [RAiD](https://utsmok.github.io/bibliofabric/raid/) | `bibliofabric.raid` | open-access research project identifiers: search, lookup, prefix listings, and the service point directory | none |
| [NSF Award Search](https://utsmok.github.io/bibliofabric/nsfawards/) | `bibliofabric.nsfawards` | award search with filters, award records by id, project outcomes, facet buckets, the v2 lookup vocabularies, and the fiscal-year export files | none |
| [Mir@bel](https://utsmok.github.io/bibliofabric/mirabel/) | `bibliofabric.mirabel` | journal titles and histories, publishers, online-access declarations, the subject taxonomy, and the partner routes under `mes/` | partner key, `MIRABEL_PARTNER_KEY`, for the `mes/` routes |
| [MeSH](https://utsmok.github.io/bibliofabric/mesh/) | `bibliofabric.mesh` | descriptor, qualifier, term, and pair lookups, JSON-LD records by id, and SPARQL | none |
| [Lobid-GND](https://utsmok.github.io/bibliofabric/lobidgnd/) | `bibliofabric.lobidgnd` | GND authority records: search, record lookup, suggest, JSONL bulk download, and reconciliation | none |
| [Identifiers.org](https://utsmok.github.io/bibliofabric/identifiersdotorg/) | `bibliofabric.identifiersdotorg` | compact identifier resolution, reverse resolution, and the namespace registry | none |
| [HK-dir kanalregister](https://utsmok.github.io/bibliofabric/hkdir/) | `bibliofabric.hkdir` | publication-channel publishers, journals, and their levels per year (DBH tables 850 to 853) | none |
| [Signposting](https://utsmok.github.io/bibliofabric/signposting/) | `bibliofabric.signposting` | the FAIR signposting of a landing page or DOI: cite-as, author, describedby, license, item, and type links, plus RFC 9264 link set documents | none |
| [JUFO](https://utsmok.github.io/bibliofabric/jufo/) | `bibliofabric.jufo` | Publication Forum channels: journals and series, book publishers by ISBN prefix, and conferences, with lookups by ISSN, ISBN prefix, name, abbreviation, and JUFO id, plus the nightly full-corpus dump through `iter_dump_records()` and the paged full-record v2 search under `client.v2` | none |
| [PubMed](https://utsmok.github.io/bibliofabric/pubmed/) | `bibliofabric.pubmed` | PubMed uid search, document summaries, full records, cross-database links, and database metadata through the NCBI E-utilities | none; optional `PUBMED_API_KEY` |
| [re3data](https://utsmok.github.io/bibliofabric/re3data/) | `bibliofabric.re3data` | filtered repository search (schema 4.0) and full repository descriptions | none |
| [VIAF](https://utsmok.github.io/bibliofabric/viaf/) | `bibliofabric.viaf` | authority clusters by id, LCCN, or source id, CQL search in full and BriefVIAF schemas, and AutoSuggest | none |
| [NASA ADS](https://utsmok.github.io/bibliofabric/nasads/) | `bibliofabric.nasads` | Solr search over the astronomy and physics literature with bibcode bigquery, query tokenization, and BibTeX, AASTeX, RIS, and XML exports | token required, `NASADS_API_TOKEN` |
| [BASE](https://utsmok.github.io/bibliofabric/base/) | `bibliofabric.base` | documents by SOLR query with facets, field projection, and offset paging, plus the repository directory and per-repository profiles | IP whitelist or `BASE_API_KEY` |
| [Open Library](https://utsmok.github.io/bibliofabric/openlibrary/) | `bibliofabric.openlibrary` | works, editions, authors, and subjects with search, ISBN lookups, subject pages, and cover URLs and downloads | none, `OPENLIBRARY_MAILTO` for the faster tier |
| [OpenAPC](https://utsmok.github.io/bibliofabric/openapc/) | `bibliofabric.openapc` | versioned release archive on Zenodo: release list, pins, downloads, and the five harvest CSVs | none |
| [JCT](https://utsmok.github.io/bibliofabric/jct/) | `bibliofabric.jct` | the Journal Checker Tool's CC0 transformative agreements: the agreement index and the per-agreement journal and institution sheets, with verbatim typed rows and raw bytes for landing | none |
| [Open Textbook Library](https://utsmok.github.io/bibliofabric/opentextbooklibrary/) | `bibliofabric.opentextbooklibrary` | openly licensed textbooks with instructor reviews, subjects, filters, and per-title MARC records | none |
| [iCite](https://utsmok.github.io/bibliofabric/icite/) | `bibliofabric.icite` | PubMed biomedicine records with citation metrics (Relative Citation Ratio, APT, NIH percentile, citing and cited PMIDs) | none |
| [OLS](https://utsmok.github.io/bibliofabric/ols/) | `bibliofabric.ols` | EBI Ontology Lookup Service 4 term search, autocomplete select, and single-term reads with synonyms across 200+ life-science ontologies | none |
| [DOAB](https://utsmok.github.io/bibliofabric/doab/) | `bibliofabric.doab` | OA books and chapters: REST search, reads by handle, and OAI-PMH harvesting | none, `DOAB_APIKEY` for callers the REST gate allows |
| [OAPEN Library](https://utsmok.github.io/bibliofabric/oapen/) | `bibliofabric.oapen` | OA books and chapters (also Big Ten Open Books): REST search, reads by handle, and OAI-PMH harvesting | none |
| [OpenStax](https://utsmok.github.io/bibliofabric/openstax/) | `bibliofabric.openstax` | the public CMS book catalog: about 130 open textbooks with search, filters, field selection, and records by id and slug | none |
| [PubTator 3](https://utsmok.github.io/bibliofabric/pubtator/) | `bibliofabric.pubtator` | NCBI text-mined entity annotations by PMID with BioC JSON, PubTator-plaintext, and BioC XML exports, publication search over the annotated corpus, entity autocomplete, and typed entity relations | none |
| [NSSD](https://utsmok.github.io/bibliofabric/nssd/) | `bibliofabric.nssd` | Chinese social sciences and humanities articles with coded search expressions, abstracts, keywords, and subject terms | none |
| [Yiigle](https://utsmok.github.io/bibliofabric/yiigle/) | `bibliofabric.yiigle` | Chinese Medical Association journals: search with facets, article metadata, DOIs, and citation counts | none, subscription for full text |
| [Wanfang](https://utsmok.github.io/bibliofabric/wanfang/) | `bibliofabric.wanfang` | Wanfang Data journal articles, theses, and conference papers: PQ search, document details, citation counts, and funding | key required, `WANFANG_API_KEY` |
| [OA Forward](https://utsmok.github.io/bibliofabric/oaforward/) | `bibliofabric.oaforward` | the Registry of Open Publishing Agreements: typed rows of the public CSV export, raw bytes, and downloads | none |
| [Thoth](https://utsmok.github.io/bibliofabric/thoth/) | `bibliofabric.thoth` | open-access book metadata: work, book, and publisher searches, DOI and UUID lookups, and raw GraphQL queries | none |
| [PubMed Central (PMC)](https://utsmok.github.io/bibliofabric/pmc/) | `bibliofabric.pmc` | the PMC ID Converter (200 ids a request) and the per-record routes of the Open Access Subset Open Data bucket: versions, objects, manifests, downloads with an md5 check | none |
| [Mendeley Data](https://utsmok.github.io/bibliofabric/mendeleydata/) | `bibliofabric.mendeleydata` | datasets by id or DOI, versions, files, folders, snapshots, metrics, and the OAI-PMH list route of the public API | none |
| [Internet Archive Scholar](https://utsmok.github.io/bibliofabric/internetarchivescholar/) | `bibliofabric.internetarchivescholar` | releases, works, containers, creators, and files of the fatcat catalog by DOI, PMID, or id, the archived copy of a paper in the Wayback Machine, and a paced download of that copy | none |
| [PANGAEA](https://utsmok.github.io/bibliofabric/pangaea/) | `bibliofabric.pangaea` | the DOI landing of every dataset (a schema.org JSON-LD record, text, BibTeX, and RIS citations, textfile and zip downloads), the search index behind the PANGAEA search engine, and the OAI-PMH provider | none; optional `PANGAEA_TOKEN` |
| [Science Data Bank](https://utsmok.github.io/bibliofabric/sciencedatabank/) | `bibliofabric.sciencedatabank` | DOI resolution through DataCite, file tree listings with md5 and size, and verified single-file downloads | none |
| [DSpace 7](https://utsmok.github.io/bibliofabric/dspace/) | `bibliofabric.dspace` | items of a DSpace 7 installation by handle, DOI, or UUID, the bitstreams of the ORIGINAL bundle over every page, and streamed downloads with an optional checksum check | none; `DSPACE_BASE_URL` names the installation |

## What every client does the same way

Every client shares one set of methods, so you learn them once. `get()`
fetches one record. `search()` returns one page, and `iterate()`, `collect()`,
`first()`, and `count()` work with the whole result set. `batch_get()` fetches
many records at once. Clients read their settings from environment variables,
accept identifiers such as DOIs in several forms, raise typed exceptions, and
retry after a rate limit on their own. The
[guide](https://utsmok.github.io/bibliofabric/guide/) explains each of these
with examples, and the pages of a client cover only what its source does
differently.

Runnable scripts for every client live in
[`packages/bibliofabric/examples/`](packages/bibliofabric/examples/), and the
[example index](https://utsmok.github.io/bibliofabric/guide/examples/) lists
them with their output.

The pages under
[Under the hood](https://utsmok.github.io/bibliofabric/bibliofabric/) describe
the core library for anyone who builds a client for a source that isn't
covered yet. If you come from `aireloom`, `aletheca`, or `stavrophora`, read
the [migration guide](https://utsmok.github.io/bibliofabric/migration/).

The [metadata issue register](https://utsmok.github.io/metadata-issues/)
lists the problems in these APIs and their data in plain language, for
readers who don't write code. The nightly contract monitor sets the status
of each issue it covers.

## Contributing

```
packages/bibliofabric/   the one distribution: src/bibliofabric/<client>/, tests/<client>/, examples/<client>/
scripts/                 code generation (scripts/unasync.py generates _sync/ twins)
docs/                    one mkdocs site (docs/<client>/)
archive/                 historical documents from the former standalone repos
.github/workflows/       one CI pipeline: lint, test matrix, docs, tag-driven publish
```

Tooling (ruff, ty, pytest, mkdocs) is configured once at the root. From the
repository root:

```bash
uv sync --all-packages --all-groups               # install the package plus dev/docs groups
uv run pytest                                     # every test suite
uv run ruff check                                 # lint
uv run ty check packages/bibliofabric/src packages/bibliofabric/tests packages/bibliofabric/examples tests scripts/unasync.py conftest.py  # type gate
uv run python scripts/unasync.py --check          # verify the committed _sync/ source twins are fresh
uv run mkdocs serve                               # docs preview
```

Releases are tag-driven. Push a tag `v<version>` (for example `v0.9.0`) and
CI builds the package, publishes `bibliofabric` to PyPI with attestations,
and creates a GitHub Release. See
[docs/contributing.md](docs/contributing.md) for contributing and
[AGENTS.md](AGENTS.md) for release details and agent guidelines.

Some modules are ported from other MIT-licensed projects. Each one names its
source in its docstring, and
[packages/bibliofabric/THIRD_PARTY_NOTICES.md](packages/bibliofabric/THIRD_PARTY_NOTICES.md)
lists them with their licence.
