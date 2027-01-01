# bibliofabric.pubmed: Project Guide

bibliofabric.pubmed is an async + generated-sync Python client for the NCBI
E-utilities (PubMed).

## Architecture

| Path | Contents |
|---|---|
| `_async/client.py` | `PubmedClient(BaseApiClient)`: base URL `https://eutils.ncbi.nlm.nih.gov/entrez/eutils`, `Accept: application/json`, the `PubmedUnwrapper`, and `QueryParameterAuth("api_key", ...)` when `PUBMED_API_KEY` is set. `tool` and `email` ride every request as plain query parameters through `common_params()` (`email` falls back to `mailto`). The constructor accepts `api_key`, `tool`, `email`, and `mailto` shortcuts via `resolve_settings()`. The `_pubmed_settings` property gives the resource modules their typed settings. Defaults: 3 req/s keyless (10 req/s automatically when `api_key` is non-blank unless `max_requests_per_second` is set explicitly), concurrency 2. |
| `_async/search.py` | `IdsResource(Resource[Uid])` on `esearch.fcgi`: offset paging through the dialect (`offset_param="retstart"`, `page_size_param="retmax"`, `count_page_size=0`), `get = unsupported_operation(...)`, `batch_size = 0`. History is caller-driven via `params={"usehistory": "y"}`; `page.meta` then carries `webenv` and `querykey`. |
| `_async/summaries.py` | `SummariesResource`: `get`/`by_ids` address records by uid (chunks of 200); `search` composes esearch-with-history plus one esummary request; `iterate`/`collect` walk `retstart` through `_walk_pages`. A per-uid upstream error becomes `NotFoundError` in `get()`. |
| `_async/records.py` | `RecordsResource`: same composition over `efetch.fcgi` with `retmode=xml`; parses the PubmedArticleSet through `articlexml.parse_article_set` and validates into `PubmedArticle`. `by_ids` chunks at 200. |
| `_async/links.py` | `LinksResource` on `elink.fcgi` (JSON): `related()` sends `cmd=neighbor`, `provider_links()` sends `cmd=prlinks` and flattens the nested `url`/`iconurl` objects before validation. |
| `_async/info.py` | `InfoResource` on `einfo.fcgi` (JSON): `database()` returns one `DbInfo`; `databases()` returns the `dblist` names. A missing `dbinfo` list becomes `NotFoundError`. |
| `articlexml.py` | Pure parser: `decode_xml` root element to record dicts for the `PubmedArticle` tree. Inline markup in titles and abstracts flattens to character data. An `eFetchResult` error document raises `APIError`; `PubmedBookArticle` elements are skipped. |
| `unwrapper.py` | `PubmedUnwrapper`: esearch `idlist` maps to one-key `{"uid": ...}` records (validated into `Uid`), esummary records order by the `uids` list, `total` reads `count`, `next_cursor` is always `None`. An `esearchresult.ERROR` raises `ConfigurationError`. |
| `models/` | `summary.py` (`Uid`, `Summary` and sub-models), `article.py` (the `PubmedArticle` tree, all `extra="allow"`), `link.py`, `info.py` (`Y`/`N` flags to booleans). |
| `dialect.py` | `EUTILS_BASE_URL`, page size constants, `PUBMED_ESEARCH_DIALECT` (offset paging, `count_page_size=0`). |
| `config.py` | `PubmedSettings` (`PUBMED_` prefix: `api_key`, `tool`, `email` on top of the base fields; raises default pace from 3.0 to 10.0 req/s when `api_key` is non-blank and `max_requests_per_second` is unset), `common_params()` (`email` falls back to `mailto`). |

## Conventions

- Base URL `https://eutils.ncbi.nlm.nih.gov/entrez/eutils`. Auth: an
  optional NCBI API key rides every request as the `api_key` query
  parameter, next to `tool` and `email`.

## Upstream facts

- Five read routes are wrapped: `esearch.fcgi`, `esummary.fcgi`,
  `efetch.fcgi`, `elink.fcgi`, `einfo.fcgi`. The PMC OA Web Service
  (`oa.fcgi`) is retired by NCBI (both hosts answer HTTP 404) and is not
  wrapped; bulk PMC content ships as PMC Article Datasets.
- 3 requests per second without an API key, 10 with one; no rate-limit
  headers are sent.
- esearch errors arrive as HTTP 200 with `esearchresult.ERROR`; the
  unwrapper raises `ConfigurationError`. esummary unknown uids arrive as
  HTTP 200 records with an `error` key; `SummariesResource.get()` raises
  `NotFoundError`. efetch malformed ids answer HTTP 400 with an XML
  `eFetchResult` ERROR document; the framework raises `APIError` on the
  status.
- `retmax=0` is the count query (empty `idlist`). `retstart` past the hit
  count answers an empty page. esearch rejects JSON POST bodies, so every
  request is GET.
- elink merges input uids with identical link results into one `LinkSet`
  with several `ids`; JSON works for `neighbor` and `prlinks`.
- `pmcrefcount` is a string or an int depending on the record.
- `references` entries of an esummary record are usually citation strings;
  some arrive as objects, so `Summary.references` accepts both.

## Testing

- Offline tests use trimmed live payloads in `tests/fixtures` and
  pytest-httpx. Settings in tests pass `_env_file=None` with every field
  explicit, so exported `PUBMED_` variables cannot leak in.
- The `api_key` path is covered by mocks only (no credentials exist).
- The composed `search()` flows are tested with one mocked esearch history
  answer plus one esummary/efetch answer; the assertions read
  `query_key`, `WebEnv`, `retstart`, and `retmax` off the second request.
