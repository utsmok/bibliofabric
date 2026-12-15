# bibliofabric.ols: Project Guide

bibliofabric.ols is an async + generated-sync Python client for the EBI
Ontology Lookup Service 4 (OLS4) at `https://www.ebi.ac.uk/ols4`: Solr
full-text search, Solr select (autocomplete), and single-term reads.

## Architecture

One generic framework layer (bibliofabric) plus an OLS-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
OlsClient / OlsSyncClient
 ├─ search(q, ...)  # GET /api/search  -> Page[OlsTerm]
 ├─ select(q, ...)  # GET /api/select  -> list[OlsTerm]
 └─ terms           # GET /api/ontologies/{ontology}/terms/{iri}
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `OlsClient(BaseApiClient)`. No credentials; keyword-only `base_url`, `http_client`, `cache`, and `mailto`. `_default_headers` sends `Accept: application/json`. `search` and `select` are client methods (single-route reads, like OpenAlex's `autocomplete`); both share `_query_params` and `_get_solr`. `_get_solr` raises `APIError` when the body has no Solr-shaped `response` object with a `docs` list, instead of reading a malformed answer as zero hits. `Page.total` carries Solr `numFound`; `Page.meta` keeps the rest of the envelope (`responseHeader`, `facet_counts`). |
| `_async/terms.py` | `TermsResource`, a plain class holding the client (like Wikidata's SPARQL resource; no framework paging applies to a single-record route). `get(ontology, iri)` requires a full IRI and percent-encodes it **twice**; `ontology` is encoded once. Guards raise `ConfigurationError` for a bare short form (`EFO_0000400`) instead of sending a URL the route would answer 400 for. |
| `dialect.py` | `OLS_API_BASE_URL`, `OLS_SEARCH_PATH`, `OLS_SELECT_PATH`, `OLS_DIALECT` (documents the Solr parameter names; the routes page with `start`, which the client does not expose). |
| `config.py` | `OlsSettings(BaseApiSettings)`, env prefix `OLS_`. Defaults: 5 requests per second, concurrency 5, cache TTL 30 days. |
| `models/` | `OlsTerm`: `iri`, `label`, `ontology_name`, `obo_id`, `short_form`, `description`, `synonyms`; every other field the routes answer stays through `extra="allow"`. |

## Conventions

- Base URL `https://www.ebi.ac.uk/ols4`; every JSON route sits under
  `/api`. No authentication. Send a descriptive `User-Agent`
  (`mailto=`).
- `search` matches labels, synonyms, and descriptions token by token;
  `exact=True` restricts it to whole labels. `select` is the
  autocomplete query; it prefers label/synonym prefix matches.
- Term IRIs are case-sensitive and must be sent percent-encoded twice
  (see quirks). Ontology ids (`efo`, `hp`, `mondo`) are lowercase in
  the docs; the route accepts the id as the ontology uses it.
- Upstream quirks are documented in `docs/ols/upstream-quirks.md`.
- stdlib logging only; errors raise bibliofabric exceptions.

## Testing

- Offline tests replay recorded live payloads with pytest-httpx in
  `tests/ols/_async/` (`search.json`, `select.json`, `term.json`); the
  root `conftest.py` generates the `tests/ols/_sync/` twins before every
  pytest run (not committed).
  `tests/ols/test_sync_in_event_loop.py` is hand-written and runs once.
- The request-shape tests assert the exact paths, including the
  double-encoded IRI (`tests/ols/_async/test_terms.py` reads
  `request.url.raw_path` because `url.path` decodes one level).
- Verify against the live API with the example scripts in
  `packages/bibliofabric/examples/ols/`.
- Gates from the repo root: `uv run pytest packages/bibliofabric/tests/ols`,
  `uv run ruff check`, `uv run ruff format --check`,
  `uv run ty check packages/bibliofabric/src/bibliofabric/ols
  packages/bibliofabric/tests/ols`, `uv run python scripts/unasync.py
  --check`, `uv run mkdocs build --strict`.

## Known gaps

- No ontology-level routes (`/api/ontologies`, individuals, properties,
  hierarchy children/parents, ancestors); the client covers term search,
  select, and single-class reads only.
- No `start`-based paging for `search`/`select`; one call answers up to
  `rows` hits.
