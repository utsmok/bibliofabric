# bibliofabric.viaf: Project Guide

bibliofabric.viaf is an async + generated-sync Python client for the VIAF
(OCLC) API.

## Architecture

| Path | Contents |
|---|---|
| `_async/client.py` | `ViafClient(BaseApiClient)`: base URL `https://viaf.org/viaf`, `Accept: application/xml` on every request (content negotiation is the only API; no `Accept` answers 307 to the HTML site), cached `clusters`, `brief_clusters`, and `suggest` resources, and a placeholder `_NullUnwrapper` (every resource parses its own bodies) |
| `_async/clusters.py` | `ViafResource[E]`: shared SRU search/iterate/collect/first/count over `GET /viaf/search` (`search_path="search"`), page size caps 10 (full) / 250 (BriefVIAF), enforced client-side by rejecting larger `page_size`, `recordSchema` param, `sortKey=holdingscount` only, offset paging through `nextRecordPosition`; `ClustersResource(path="")` with `get`/`exists` via `/viaf/{id}`, `by_lccn`, `by_source_id` (literal pipe `/viaf/sourceID/{CODE}|{localId}`), `explain`; `BriefClustersResource(record_schema="BriefVIAF")` |
| `_async/suggest.py` | `SuggestResource` over `GET /viaf/AutoSuggest?query=` with per-call `Accept: application/json`; null `result` maps to `[]`; unknown hit keys become `source_ids`; the query is sent unquoted (prefix matching rejects inverted or quoted strings) |
| `cluster.py` | `parse_cluster(root)`: cluster XML to dicts; drops `links` and `Document` elements (2.5k spam nodes per popular cluster), wraps repeated children in lists |
| `sru.py` | `parse_search_response(root)` (SRU 1.1 envelope: records, `numberOfRecords`, `nextRecordPosition`, echoed query) and `parse_explain(root)` (host, index names, defaults) |
| `models.py` | `ViafCluster` (snake_case aliases for the camelCase XML), `ViafBriefCluster`, `ViafSuggestion`, `ViafExplain`, submodels, `SafeInt`/`SafeList`/`SafeStr` coercers, `extra="allow"` |
| `dialect.py` | `VIAF_*` constants, `VIAF_DIALECT`, `cql()` builder, `CQL_RELATIONS` |
| `config.py` | `ViafSettings` (`VIAF_` prefix), 2 requests per second, concurrency 2 |

Paging uses the offset/`nextRecordPosition` scheme of SRU, surfaced as
`page=` on `search()` and `next_cursor` on `Page`; `iterate()` walks that
cursor and trims the final page to the caller's `limit`.

## Upstream facts (verified live, November 2026)

- `GET /viaf/{id}/viaf.json` is dead (404). XML comes from `GET /viaf/{id}`
  with `Accept: application/xml`; JSON with `application/json`.
- Missing cluster: HTTP 404 with a text body. The framework maps it to
  `NotFoundError`, so `get()` raises and `exists()` returns `False`.
- The explain answer advertises `maximumRecords` default 250, but the server
  clamps 10 (full) / 250 (BriefVIAF); the client rejects a `page_size`
  above the schema's cap before sending.
- Unknown index or empty result: HTTP 200, `numberOfRecords` 0. Bad CQL
  silently falls back to `serverChoice`; no SRU diagnostics appear.
  An empty `query` parameter is different: the route answers HTTP 200 with
  the SRU `explainResponse` instead of a search answer. The client rejects
  an empty query with `ConfigurationError` before sending.
- AutoSuggest: `result` is `null` (not `[]`) with no hits; no total, no
  paging, at most 10 hits; matching is a prefix match on leading words
  (`austen` hits, `Austen, Jane` does not).
- Full dumps are gated behind an OCLC download agreement; no open bulk
  endpoint.

## Conventions

- Base URL `https://viaf.org/viaf`. No authentication; `Accept:
  application/xml` on every request, because content negotiation is the
  only way in.

## Testing

- Fixtures in `tests/viaf/fixtures` are real answers trimmed by
  `/tmp/viaf_sweep_artifacts/make_fixtures.py` (drop `links`, cap repeated
  children, rewrite `nextRecordPosition` to match the kept records).
- Offline tests use pytest-httpx; settings pass `_env_file=None`.
- Request-shape tests assert the literal paths (`/viaf/102333412`,
  `/viaf/sourceID/WKP|Q36322`), the `Accept` headers, and the SRU params.
