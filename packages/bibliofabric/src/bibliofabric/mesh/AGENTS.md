# bibliofabric.mesh: Project Guide

bibliofabric.mesh is an async + generated-sync Python client for the MeSH
RDF API (lookups, per-id records, and SPARQL) on `id.nlm.nih.gov`.

## Architecture

One generic framework layer (bibliofabric) plus a MeSH-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins:

```
MeshClient / MeshSyncClient
 ├─ lookup       # /lookup/{descriptor,term,pair,qualifiers,details,years,label}
 ├─ records      # /{id}.json RDF-as-JSON-LD record routes
 └─ sparql       # /sparql SELECT, ASK, and CONSTRUCT queries
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `MeshClient(BaseApiClient)`. No credentials; keyword-only `base_url`, `http_client`, and `mailto`. `_default_headers` sends `Accept: application/json`. One host serves everything, so no second client instance exists. Resources are cached properties. |
| `_async/lookup.py` | `LookupResource(Resource[LookupHit])` with one method per lookup route: `descriptors` (with `year=`), `terms`, `pairs`, `qualifiers`, `details` (`DescriptorDetails`), `years`, `labels` (label strings, not hits). Client-side guards raise `ConfigurationError` for a `match` outside `exact|contains|startswith` and a `limit` outside 1 to 50, both of which the API would answer with HTTP 400. `search = unsupported_operation(...)`; the routes answer unpaged arrays. `batch_size = 0`. |
| `_async/records.py` | `RecordsResource(Resource[MeshRecord])`. `_item_path` normalizes the id (bare id, full URI, or with `.json`) into `{id}.json`. `_validate` raises `NotFoundError` for the empty `{}` document the route answers (with HTTP 200) for missing or retired ids; `exists()` probes with `GET` because `HEAD` cannot decide existence. |
| `_async/sparql.py` | `SparqlResource` (a plain class holding the client, like Wikidata's). `query`/`query_post` wrap the core `run_sparql` and validate `SparqlResult`; `query_text` sends `format=` plus a matching `Accept` for JSON, XML, CSV, TSV (SELECT) and RDF/XML, JSON-LD, TURTLE, N3 (CONSTRUCT); `iterate` pages SELECT rows through the endpoint `offset` and stops on a short page. Guards: `limit` 1 to 1000, non-negative `offset`, `page_size` 1 to 1000. |
| `dialect.py` | `MESH_BASE_URL`, `MESH_DIALECT` (defaults; only guards `select`), `LOOKUP_LIMIT_MAX` (50), `SPARQL_LIMIT_MAX` (1000). |
| `ids.py` | `normalize_mesh_id`: bare id, full URI (including `/2015/` versioned graph URIs), or with a format suffix to the bare id. Exported. |
| `config.py` | `MeshSettings(BaseApiSettings)`, env prefix `MESH_`. Defaults: 2 requests per second, concurrency 2 (the acceptable use policy caps the SPARQL endpoint at 500 requests per minute per IP). |
| `models/` | `LookupHit` (`resource`, `label`), `DescriptorTerm`, `DescriptorDetails`, `JsonLdText`, `MeshRecord` (`@id` to `resource`, `@type` to `record_type`, plus `identifier`, `label`, `label_text` property; every RDF predicate stays through `extra="allow"`), and the core `Sparql*` models re-exported. |

## Conventions

- Base URL `https://id.nlm.nih.gov/mesh`. No authentication. Send a
  descriptive `User-Agent` (`mailto=`).
- Lookup hits are `{"resource": <URI>, "label": <str>}`; a miss is `[]`
  with status 200. Pair hits join both ids (`D001249Q000188`) and labels
  (`Asthma/drug therapy`).
- Labels match case-insensitively. `descriptors()` takes `year=`
  (`current` default; `lookup.years()` lists `current`, `2026`, `2025`,
  `2024`).
- SPARQL subjects can carry the yearly graph segment
  (`mesh/2015/D018021`) even with `year=current`; `normalize_mesh_id`
  strips it. Malformed queries answer HTTP 500 with plain text.
- Upstream quirks are documented in `docs/mesh/upstream-quirks.md`.
- stdlib logging only; errors raise bibliofabric exceptions.

## Testing

- Offline tests mock HTTP with pytest-httpx in `tests/_async/`; the root
  `conftest.py` generates the `tests/_sync/` twins before every pytest run
  (not committed). `tests/mesh/test_sync_in_event_loop.py` is hand-written
  and runs once.
- Real payload fixtures live in `tests/fixtures/` (trimmed live records of
  the descriptor, qualifier, and term families, plus a `details` answer).
- Verify against the live API with the example scripts in
  `packages/bibliofabric/examples/mesh/`.
- Gates from the repo root: `uv run pytest packages/bibliofabric/tests/mesh`,
  `uv run ruff check`, `uv run ruff format --check`,
  `uv run ty check packages/bibliofabric/src/bibliofabric/mesh
  packages/bibliofabric/tests/mesh`, `uv run python scripts/unasync.py
  --check`, `uv run mkdocs build --strict`.

## Known gaps

- No loader for the annual N-Triples dump (`mesh.nt.gz`, the full
  vocabulary); the SPARQL endpoint and record routes serve the same data.
- The record routes also serve `.rdf`, `.n3`, `.ttl`, and `.html`; the
  client wraps only `.json`. CONSTRUCT answers stay untyped text
  (`query_text`).
