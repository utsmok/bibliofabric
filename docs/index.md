# bibliofabric

Typed async and sync Python clients for scholarly metadata APIs, published as
one package. The [core](bibliofabric/index.md) owns HTTP, authentication,
retries, rate limiting, paging, batch retrieval, identifier normalization, and
typed resource clients. Each client is a subpackage named after its source and
adds only what is specific to its API. All clients ship async clients alongside
generated sync twins (`<Name>SyncClient`) and `py.typed`.

```bash
uv add bibliofabric
```

Requires Python 3.12 or newer.

| Client | API |
|---|---|
| [Core](bibliofabric/index.md) (`bibliofabric`) | the framework every client builds on (no API of its own) |
| [OpenAlex](openalex/index.md) (`bibliofabric.openalex`) | OpenAlex |
| [OpenAIRE](openaire/index.md) (`bibliofabric.openaire`) | OpenAIRE Graph API (V4), Scholexplorer |
| [Crossref](crossref/index.md) (`bibliofabric.crossref`) | Crossref REST API |
| [ROR](ror/index.md) (`bibliofabric.ror`) | ROR (research organizations and funders) |
| [Zenodo](zenodo/index.md) (`bibliofabric.zenodo`) | Zenodo REST API and OAI-PMH |
| [DataCite](datacite/index.md) (`bibliofabric.datacite`) | DataCite REST API and public GraphQL |
| [OpenCitations](opencitations/index.md) (`bibliofabric.opencitations`) | OpenCitations Index and Meta APIs |
| [DOI](doi/index.md) (`bibliofabric.doi`) | DOI registration agency lookup, content negotiation, and Handle records |
| [Semantic Scholar](semanticscholar/index.md) (`bibliofabric.semanticscholar`) | Semantic Scholar Graph, Recommendations, and Datasets APIs |
| [ORCID](orcid/index.md) (`bibliofabric.orcid`) | ORCID Public API v3.0 |
| [Europe PMC](europepmc/index.md) (`bibliofabric.europepmc`) | Europe PMC REST web services and annotations API |
| [Wikidata](wikidata/index.md) (`bibliofabric.wikidata`) | Wikidata (action API, REST API, and SPARQL) |
| [DOAJ](doaj/index.md) (`bibliofabric.doaj`) | DOAJ (open access journals and articles) |
| [ISSN Portal](issn/index.md) (`bibliofabric.issn`) | ISSN Portal |
| [arXiv](arxiv/index.md) (`bibliofabric.arxiv`) | arXiv API |
| [bioRxiv and medRxiv](rxiv/index.md) (`bibliofabric.rxiv`) | bioRxiv and medRxiv API |

The [deferred list](roadmap/deferred.md) records what each client leaves out.

## Which client do I need?

- You want records from **OpenAlex** (works, authors, institutions,
  funders, sources): use **OpenAlex**.
- You want records from **OpenAIRE** (research products, projects,
  organizations, persons, Scholix links): use **OpenAIRE**.
- You want records from **Crossref** (works, journals, funders, members):
  use **Crossref**.
- You want records from **ROR**: use **ROR**.
- You want records from **Zenodo**: use **Zenodo**.
- You want records from **DataCite**: use **DataCite**.
- You want citation links from **OpenCitations**: use **OpenCitations**.
- You want to resolve a **DOI** (registration agency, metadata, or Handle
  record): use **DOI**.
- You want records from **Semantic Scholar**: use **Semantic Scholar**.
- You want records from **ORCID**: use **ORCID**.
- You want records from **Europe PMC**: use **Europe PMC**.
- You want records from **Wikidata**: use **Wikidata**.
- You want records from **DOAJ**: use **DOAJ**.
- You want records from the **ISSN Portal**: use **ISSN Portal**.
- You want preprints from **arXiv**: use **arXiv**.
- You want preprints from **bioRxiv** or **medRxiv**: use **bioRxiv and
  medRxiv**.
- You are building a client for **another scholarly API** in this style:
  build on **the core**. Start with the
  [Building a client guide](bibliofabric/writing-a-client.md) and the
  [client quick start](bibliofabric/client.md), which cover settings, auth,
  dialects, unwrappers, resource hooks, and sync twins.
- You come from **aireloom, aletheca, or stavrophora**: read the
  [migration guide](migration.md).
- You want to see **planned API clients and the canonical entity fusion
  architecture**: explore the [Roadmap & Architecture](roadmap/index.md)
  section.

Requires Python 3.12 or newer. See the [contributing guide](contributing.md)
to set up the repository and run the test and lint gates.
