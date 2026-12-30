# bibliofabric.wikidata: Project Guide

bibliofabric.wikidata is an async + generated-sync Python client for Wikidata's read interfaces.

## Architecture

One generic framework layer (bibliofabric) plus a Wikidata-specific overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins:

```
WikidataClient / WikidataSyncClient   # _async/client.py -> _sync/client.py
 ├─ entities                                  # EntitiesResource: facade over two views
 ├─ claims, sitelinks                        # Action API helpers (plain clients)
 ├─ items, properties, statements            # Wikibase REST API (plain clients)
 ├─ entity_data, lexemes, utilities          # EntityData, lexeme REST, Action modules
 └─ sparql                                   # SparqlResource over _WikidataQueryClient
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `WikidataClient(BaseApiClient)` on `https://www.wikidata.org` (one host for `w/api.php` and `w/rest.php/wikibase/v1`), and `_WikidataQueryClient(BaseApiClient)` on `https://query.wikidata.org`. The main client constructor takes keyword-only `base_url`, `http_client`, and `mailto` (an explicit `mailto` wins over the settings value); the query client receives the main client's settings and limiter instance, so the two hosts share one pace through rate classes (`default`, `sparql`). `aclose()` closes the SPARQL subclient even when closing the main HTTP client fails. |
| `_async/base.py` | `WikidataResource[E]`: `WIKIDATA_DIALECT` and id normalization via `normalize_wikidata_id`; `join_values()` pipes sequences for MediaWiki multi-value parameters. |
| `_async/entities.py` | `EntitiesResource` covers `wbgetentities` and `wbsearchentities` (redesign N3: no `client.search`). It is a plain facade class composing two private `Resource` views: `_EntityGetView[Entity]` (`get()` with `select=` (mapped to `props`), `params` extras (`languages`, `sitefilter`, `redirects`), `exists()` on top of `get()` (no HEAD route upstream), chunked `batch_get()` at 50 ids, ordered `iterate_ids()` (validates `on_error` eagerly)) and `_EntitySearchView[EntitySearchResult]` (`search()`, `iterate()`, `collect()`, `first()` with `language`, `uselang`, `entity_type`, `strict_language`; `count()` raises: no total). The facade delegates with explicit typed signatures because `Resource[E].search` returns `Page[E]`, so a lighter search model cannot override it (LSP; `ty` is zero-diagnostics). Redirect ids answer with the target entity; `_fetch_batch_chunk` keys them under the requested id through the payload's `redirects` member, and `_strip_redirect_marker` removes the `_redirected_from` annotation from the returned entities' `model_extra`. |
| `_async/rest_items.py` (search/suggest) | `_rest_search_page()` serves `ItemsResource.search()/suggest()` and `PropertiesResource.search()/suggest()` (routes `/search/{kind}` and `/suggest/{kind}`, one page, `page_size` maps to `limit`, `offset` is the row index, returns `Page[RestSearchResult]` with `total=None`). |
| `_async/claims.py` | `ClaimsResource` (`wbgetclaims`): `get(id, *, property_id=, rank=)` with `rank: Literal["deprecated", "normal", "preferred"]`. |
| `_async/sitelinks.py` | `SitelinksResource`: `wbgetentities` with `props=sitelinks[/urls]` and `sitefilter`. |
| `_async/rest_items.py` | `ItemsResource` (REST item GET, labels/descriptions with and without fallback, per-site sitelink; rejects `P` ids) and `PropertiesResource` (property GET, `property-data-types`; rejects `Q` ids). |
| `_async/statements.py` | `StatementsResource`: REST statements for items and properties only (lexeme/media ids raise `ConfigurationError`; optionally filtered by `property_id`), and one statement by id (`$` URL-encoded; ids without `$` raise `ConfigurationError`). |
| `_async/entity_data.py` | `EntityDataResource`: `Special:EntityData/{id}.{output_format}` (`json` parsed to `Entity`, RDF formats as text documents, `revision=`; resolves redirect ids through the payload's `redirects` member), and `negotiate()` through `/entity/{id}` on the configured `base_url` host (303). |
| `_async/lexemes.py` | `LexemesResource`: the WikibaseLexeme REST lexeme route (`wikibaselexeme/v0`); forms and senses come inside the payload, per-form/sense routes do not exist; rejects non-`L` ids with `ConfigurationError`. |
| `_async/utilities.py` | `UtilitiesResource` for `wbavailablebadges`, `wbformatentities`, `wbformatvalue`, `wbparsevalue`, `wbsgetsuggestions` (requires `entity` or `property_ids`), and `wbcheckconstraints` (entity parameter is `id`). Every method raises on the HTTP 200 error envelope and chunks at 50 ids (`format_entities`, `check_constraints`, `suggestions`'s `property_ids`), merging the answers. |
| `_async/sparql.py` | `SparqlResource`: `query()` (GET, typed `SparqlResult`), `query_post()` (read-only POST with `retry=True`), `query_text()` (raw body in any format). |
| `dialect.py` | Paths (`ACTION_PATH`, `REST_PREFIX`, `SPARQL_*`), limits (`MAX_IDS_PER_REQUEST` 50, `MAX_SEARCH_LIMIT` 50), `WIKIDATA_DIALECT` (`limit` page size, `continue` offset paging, `search` query, no page numbers, no cursor, no sort, no select). |
| `ids.py` | `normalize_wikidata_id()`: bare `Q`/`P`/`L` id from ids, wiki URLs, and entity URLs; rejects bare digits (the prefix letter is required), `M` (MediaInfo), and junk. |
| `unwrapper.py` | `WikidataUnwrapper`: raises on the HTTP 200 `{"error": {...}}` envelope (`no-such-entity` to `NotFoundError`, transient codes `ratelimited`, `cirrussearch-too-busy-error`, `maxlag`, and `readonly` to `RateLimitError` which `WikidataClient` retries via `_map_attempt`/`_is_retryable` on the `MediaWiki-API-Error` header, everything else `APIError`, with request and response attached by callers), reads `search` records and single entities. |
| `config.py` | `WikidataSettings(BaseApiSettings)`, env prefix `WIKIDATA_`, `uniform_pace_clears_rate_limits = True`. Defaults: 2 requests per second, concurrency 1, `rate_limits={"sparql": 0.5}`. |
| `models/` | Pydantic v2 models (`Entity`, `Claim`, `Snak`, REST models, `SparqlResult`), `extra="allow"`. |

## Conventions

- Base URL `https://www.wikidata.org` for the Action API (`w/api.php`) and
  the Wikibase REST API; SPARQL runs on `https://query.wikidata.org`. No
  authentication.
- Action API errors answer HTTP 200 with `{"error": {code, info}}`; the unwrapper raises before validation.
- `wbgetentities` answers `toomanyvalues` above 50 ids; every batch path chunks at 50.
- `wbsearchentities` reports no total; `entities.count()` raises `ConfigurationError`; REST search/suggest return one page with `total=None`.
- Parameters never shadow builtins: `entity_type`, `property_id`, `output_format`; model fields use snake_case with wire aliases (`concept_uri`, `type_label`, `discuss_link`, `Snak.property_id` alias `property`).
- `redirects` accepts `yes`/`no`; `wbgetclaims` rank accepts `deprecated`/`normal`/`preferred` only.
- REST payload shape differs from the Action API (string label maps, `{type, content}` values, list qualifiers). `_fields` is documented but the API rejects it.
- SPARQL POST is read-only and carries `retry=True`.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/wikidata`, and verify against the real API with the example scripts in `packages/bibliofabric/examples/wikidata/`.

## Testing

`tests/_async/` is the source of truth (`tests/_sync/` is generated by the root `conftest.py` before every pytest run and is not committed, plus hand-written `tests/test_sync_in_event_loop.py`). Tests without I/O live directly under `tests/` (`test_ids.py`, `test_unwrapper.py`; the shared settings behavior is tested in `packages/bibliofabric/tests/test_settings_matrix.py`). Tests use pytest-httpx: responses are registered with `add_response(json=...)` without URLs, and the outgoing shape is asserted through `httpx_mock.get_requests()`. Real payload fixtures live in `tests/fixtures/`.

## Known gaps

- Write modules of the Action API (`wbeditentity`, `wbsetlabel`, `wbsetclaim`, and the rest) are out of scope.
- SPARQL UPDATE is out of scope (the service is read-only for this client).