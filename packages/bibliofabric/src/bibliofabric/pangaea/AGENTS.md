# bibliofabric.pangaea: Project Guide

The Pangaea client (`bibliofabric.pangaea`) is an async + generated-sync Python client for PANGAEA, the Data Publisher for Earth and Environmental Science: the DOI landing of each dataset, the search index behind the PANGAEA search engine, and the OAI-PMH provider.

## Architecture

One generic framework layer (bibliofabric) plus a PANGAEA-specific overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`PangaeaSyncClient`, `DatasetsSyncResource`, `MetadataSyncResource`). The resources live in the `_async/resources/` package, which the generator walks like any other folder.

```
PangaeaClient / PangaeaSyncClient        # _async/client.py -> _sync/client.py
 ├─ datasets                           # _async/resources/datasets.py -> _sync/resources/datasets.py (cached_property)
 ├─ metadata                           # _async/resources/metadata.py -> _sync/resources/metadata.py (cached_property)
 └─ oai                                # core OaiPmhResource on ws.pangaea.de (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `PangaeaClient(BaseApiClient)`. No credentials; an optional `token` becomes `HeaderAuth("Authorization", "Bearer …")`. One `BaseApiClient` whose base URL is the DOI landing host; the `ws.pangaea.de` routes are absolute URLs, so no second client is needed. `search_url` and `oai_endpoint` are read-only properties. No client-wide `Accept` header: each request names its representation. |
| `_async/resources/datasets.py` | `DatasetsResource(Resource[PangaeaDataset])`: `get()` sends `Accept: application/ld+json` to the upper-case DOI path and validates the JSON-LD document through the core `NullUnwrapper`; `select` raises. `_normalize_id` is `pangaea_number`; `_item_path` builds `10.1594/PANGAEA.<n>`. `citation(id, output_format)` reads `?format=citation_<style>`. `download(dataset, rendition, dest)` takes a record or an id (fetched first) and a `PangaeaDistribution` or a media type, and streams through the core `download()` with the rendition's media type as `Accept`; no checksum exists. `search`, `iterate`, `collect`, `first`, `count`, `batch_get` are `unsupported_operation`. |
| `_async/resources/metadata.py` | `MetadataResource(Resource[PangaeaSearchHit])` with `path` = the absolute Elasticsearch URL, `search_method = "POST"`, and `SEARCH_DIALECT` (`size`/`from`, `q`, window cap 10,000). `_unwrapper` is `PangaeaSearchUnwrapper`. `_build_search_body` nests `q` into `query.query_string` (`match_all` without a query), sets `size` and `from`, defaults `_source` to exclude `xml`, and passes every other key (caller `params=`) to the top level of the body. `get`, `exists`, `batch_get` are `unsupported_operation`. |
| `_sync/**` | Generated sync twins from `_async/**`; never edit by hand. |
| `dialect.py` | Constants: `PANGAEA_API_BASE_URL`, `PANGAEA_SEARCH_URL`, `PANGAEA_OAI_ENDPOINT`, `JSONLD_ACCEPT`, `PANGAEA_SEARCH_MAX_PAGE_SIZE` (1000), `PANGAEA_SEARCH_WINDOW` (10,000), `SEARCH_DIALECT`, `DATASET_DIALECT`, `CitationFormat`, `CITATION_FORMATS`, `CITATION_ACCEPT`. |
| `ids.py` | Pure helpers: `pangaea_number` (number, `PANGAEA.<n>`, DOI in any case, doi.org or doi.pangaea.de URL), `pangaea_doi` (upper case), `oai_identifier`, `PANGAEA_DOI_PREFIX`. |
| `models/dataset.py` | The JSON-LD models on `_JsonLd` (snake_case fields, `alias_generator=to_camel`, `@type`/`@id`/`@reverse`/`@context` aliases): `PangaeaDataset` (+ `PangaeaAgent`, `PangaeaCreativeWork`, `PangaeaPlace`, `PangaeaGeo`, `PangaeaSize`, `PangaeaVariable`, `PangaeaDefinedTermSet`, `PangaeaDefinedTerm`, `PangaeaFunding`, `PangaeaDistribution`) and the pure helper `downloadable_renditions`. A single object where a list is expected is wrapped (`_listify`). |
| `models/search.py` | `PangaeaSearchHit`: the flattened Elasticsearch hit (`_id`, `_score`, `_source`, and the parsed `xml-thumb`). |
| `thumb.py` | `flatten_hit(hit)`: merges `_source` and the fields parsed from `xml-thumb` (`md:SearchResult`: citation, extent, `md:size`, `technicalInfo` entries). A malformed thumbnail raises `APIError`. |
| `unwrapper.py` | `PangaeaSearchUnwrapper`: `results` flattens `hits.hits`, `total` reads `hits.total` (a plain number here, or `{value}` elsewhere), `meta` keeps `took`, `timed_out`, `max_score`. The DOI landing needs no unwrapper (core `NullUnwrapper`). |
| `config.py` | `PangaeaSettings(BaseApiSettings)`, env prefix `PANGAEA_`, `.env` support. Fields `base_url`, `search_url`, `oai_endpoint`, `token`. Defaults: 2 requests per second (the source publishes no limit), concurrency 5. |

## Conventions

- Three hosts: `doi.pangaea.de` (landing, citations, `?format=textfile|zip` downloads), `download.pangaea.de` (uploaded files, absolute URLs in the records), `ws.pangaea.de` (search index, OAI-PMH provider). No authentication on any.
- DOIs are upper case on the landing; a lower-case DOI answers 301, so every id is normalized before the request.
- Errors raise: an unknown number is an HTML 404 (`NotFoundError`), a moratorium or signup download is 401 (`AuthError`), a bad `format` is 400, an OAI-PMH error is HTTP 200 and the harvester maps the code.
- The record declares no checksum and no byte size; `download()` verifies nothing.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/pangaea`. To check behavior against the real hosts, run the example scripts in `packages/bibliofabric/examples/pangaea/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. Tests use pytest-httpx. Settings are built in `conftest.py` with every field explicit; `OAI_ROUTE` is the regex that matches every OAI-PMH request, because pytest-httpx compares query strings. Real payload fixtures live in `tests/fixtures/` (recorded 2026-12-29): eight JSON-LD records (table, series, moratorium, upload, single creator, unpublished, signup, bounding box), the 404 and error pages, a table, a zip, three citations, two search answers with two error bodies, and nine OAI answers. `tests/_async/test_models.py` pins the model properties; `test_metadata.py` pins the POST body of the search.

## Known gaps

- The metadata formats `pan_md`, DataCite XML, ISO 19139, DIF, and the `linkset` representations of the landing are not wrapped; the OAI-PMH provider serves `pan_md` and `datacite4` through `client.oai`.
- The SOAP data warehouse, the `dds-fdp` and `dds-fgp` value-added download services, the parameter annotator, and the term dictionary of `ws.pangaea.de` are outside the client.
- `iterate()` on the search index stops at the 10,000-hit window; the `search_after` parameter of Elasticsearch is not wrapped.
- No token was available in the sweep, so the bearer-token download of a moratorium dataset was not exercised live; the header is sent through the core `HeaderAuth`.
