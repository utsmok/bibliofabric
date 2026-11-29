# bibliofabric

Typed async and sync Python clients for scholarly metadata APIs, published as
one package. The core owns HTTP with retries and rate limiting, authentication,
error mapping, paging, batch retrieval, identifier normalization, and typed
resource clients. Each client is a subpackage named after its source and adds
only what is specific to its API.

```bash
uv add bibliofabric
```

Requires Python 3.12 or newer.

| Subpackage | API |
|---|---|
| `bibliofabric` | core framework (no API) |
| `bibliofabric.openalex` | OpenAlex |
| `bibliofabric.openaire` | OpenAIRE Graph API (V4), Scholexplorer |
| `bibliofabric.crossref` | Crossref REST API |
| `bibliofabric.ror` | ROR (research organizations and funders) |
| `bibliofabric.zenodo` | Zenodo REST API and OAI-PMH |
| `bibliofabric.datacite` | DataCite REST API and public GraphQL |
| `bibliofabric.opencitations` | OpenCitations Index and Meta APIs |
| `bibliofabric.doi` | DOI registration agency lookup, content negotiation, and Handle records |
| `bibliofabric.semanticscholar` | Semantic Scholar Graph, Recommendations, and Datasets APIs |
| `bibliofabric.orcid` | ORCID Public API v3.0 |
| `bibliofabric.europepmc` | Europe PMC REST web services and annotations API |
| `bibliofabric.wikidata` | Wikidata (action API, REST API, and SPARQL) |
| `bibliofabric.doaj` | DOAJ (open access journals and articles) |
| `bibliofabric.issn` | ISSN Portal |
| `bibliofabric.arxiv` | arXiv API |
| `bibliofabric.rxiv` | bioRxiv and medRxiv API |

Every client ships an async client (`<Source>Client`) and a generated sync
twin (`<Source>SyncClient`, generated from `_async/` by `scripts/unasync.py`),
plus `py.typed`:

```python
from bibliofabric.openalex import OpenAlexClient, OpenAlexSyncClient, WorksFilters

filters = WorksFilters(publication_year=2024, is_oa=True)

async with OpenAlexClient() as client:
    page = await client.works.search(filters, query="photosynthesis")

with OpenAlexSyncClient() as client:
    page = client.works.search(filters, query="photosynthesis")
```

Every other client follows the same pattern with its own source name, for
example `from bibliofabric.crossref import CrossrefClient` or
`from bibliofabric.ror import RorClient`.

Documentation: <https://utsmok.github.io/bibliofabric/>. If you come from
`aireloom`, `aletheca`, or `stavrophora`, read the
[migration guide](docs/migration.md).

## Repository layout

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
uv run pytest                                     # every test suite (live tests deselected)
uv run ruff check                                 # lint
uv run ty check packages/bibliofabric/src packages/bibliofabric/tests packages/bibliofabric/examples tests scripts/unasync.py  # type gate
uv run python scripts/unasync.py --check          # verify generated _sync/ twins are fresh
uv run mkdocs serve                               # docs preview
```

Releases are tag-driven: push a tag `v<version>` (for example `v0.9.0`) and CI
builds, publishes `bibliofabric` to PyPI, and creates a GitHub Release. See
[docs/contributing.md](docs/contributing.md) for contributing and
[AGENTS.md](AGENTS.md) for release details and agent guidelines.
