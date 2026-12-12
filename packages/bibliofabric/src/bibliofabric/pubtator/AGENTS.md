# bibliofabric.pubtator: Project Guide

bibliofabric.pubtator is an async + generated-sync Python client for the
NCBI PubTator 3 text-mining API
(`https://www.ncbi.nlm.nih.gov/research/pubtator3-api`).

## Architecture

| Path | Contents |
|---|---|
| `_async/client.py` | `PubtatorClient(BaseApiClient)`: base URL `https://www.ncbi.nlm.nih.gov/research/pubtator3-api`, the `PubtatorUnwrapper`, and no auth (the API needs no key). Defaults: 3 req/s, concurrency 2. |
| `_async/documents.py` | `DocumentsResource(Resource[SearchDocument])` on `search/`: publication search over the annotated corpus, paged by the 1-based `page` parameter with a fixed page size of 10 (`page_size_param=None`). `get` and `exists` are `unsupported_operation`. `count()` reads the upstream `count` member; `Page.meta` carries `facets`, `page_size`, `current`, and `total_pages`. |
| `_async/export.py` | `ExportResource` on `publications/export/biocjson`: `get()` and `by_ids()` parse BioC JSON into `BiocDocument` (chunks of 100 ids); `raw()` returns the `pubtator` and `biocxml` plaintext formats as a string. `full=True` requests PMC full text. An upstream 400 for an unknown PMID becomes `NotFoundError` in `get()`. |
| `_async/entities.py` | `EntitiesResource` on `entity/autocomplete/`: mention-to-entity lookup with optional `concept` and `limit` filters. |
| `_async/relations.py` | `RelationsResource` on `relations` (no trailing slash): typed entity relations filtered by `e1`, optional `e2`, and optional `type`. |
| `unwrapper.py` | `PubtatorUnwrapper`: reads `results` and `count` from the search envelope, keeps `facets` and the page members in `meta`, no cursor. A body without a `results` list raises `APIError`. |
| `models/` | `bioc.py` (the BioC JSON tree; passage infons stay raw dictionaries, annotation and relation infons are typed `BiocEntity` models with `int | str` normalized ids), `search.py` (`SearchDocument`, `SearchCitations`; `meta_*` fields survive through `extra="allow"`), `entity.py` (`EntityMatch`, `EntityRelation`). |
| `dialect.py` | `PUBTATOR_API_BASE_URL`, `SEARCH_PAGE_SIZE`, `EXPORT_BATCH_SIZE`, `PUBTATOR_SEARCH_DIALECT` (page-number paging, `query_param="text"`, no page-size parameter). |
| `config.py` | `PubtatorSettings` (`PUBTATOR_` prefix; 3 req/s and concurrency 2 defaults, no credential fields). |
| `export.py` | Registers the `SearchDocument` adapter on the core `as_record` dispatch, so PubTator search hits work with the shared export writers. |

## Conventions

- Base URL `https://www.ncbi.nlm.nih.gov/research/pubtator3-api`. No auth
  strategy: the API takes no key, and upstream paces callers at 3 requests
  per second, which the default settings enforce.

## Upstream facts

- Five read routes are wrapped: `search/`, `publications/export/{biocjson,
  biocxml,pubtator}`, `entity/autocomplete/`, and `relations`. The export
  route also accepts POST with a JSON body (for very long id lists); the
  client chunks GET requests at 100 ids instead, so retries stay possible.
- Trailing slashes are part of the routes: `search/` and
  `entity/autocomplete/` redirect without theirs (301), while `relations/`
  with a slash answers 404. The client pins each path as the API wants it.
- The search page size is fixed at 10; upstream ignores `page_size`.
  Paging is 1-based `page`, no cursor, no sort.
- `full=true` on the export route is the PMC full-text switch: the answer
  then carries every section (170 passages for a typical article), `id`
  holds the PMCID digits, and `_id` becomes `pmid|pmcid`. `pmcids` without
  `pmids` is rejected (HTTP 400) despite the docs listing it.
- One unknown PMID fails the whole export request with HTTP 400 ("Could
  not retrieve publications"); there is no per-id error report.
- The export `concepts` filter is ignored upstream (answers still carry
  other biotypes; bogus values are accepted), so the client does not send
  it. Filter parsed annotations by `infons.type` instead.
- Search `facets` carry a `journal` histogram on text queries and stay raw
  on `Page.meta`.
- Entity keys are `@TYPE_name` accessions (`@GENE_CFTR`) from
  autocomplete, not display names. The relations `type` filter honors
  values like `associate`, `treat`, `inhibit`; the `relations` and `pmids`
  parameters of that route are ignored upstream.
- `BiocEntity.normalized_id` is an int for NCBI Gene and taxonomy ids and
  a string for MeSH and LitVar ids; `normalized` follows the same split.
- Annotation infons beyond the typed fields (variant `hgvs`, `rsids`,
  gene `ncbi_homologene`, and others) survive through `extra="allow"`;
  passage infons vary per section type and stay a raw dictionary.

## Testing

- Offline tests use trimmed live payloads in `tests/fixtures` and
  pytest-httpx. Settings in tests pass `_env_file=None` with every field
  explicit, so exported `PUBTATOR_` variables cannot leak in.
- The models were validated against 673 real BioC documents (abstract-only
  and `full=true` full text) and 373 search hits collected in December
  2026; the sweep payloads are trimmed into the committed fixtures.
- The example script `packages/bibliofabric/examples/pubtator/quickstart.py`
  is the live check.
