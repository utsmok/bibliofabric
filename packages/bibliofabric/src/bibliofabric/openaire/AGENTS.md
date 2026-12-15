# OpenAire

The OpenAire client (`bibliofabric.openaire`) is a Python client (async source + generated sync twin) for the OpenAIRE Graph API
(V4) and the Scholexplorer API. It sits on the shared bibliofabric core (auth,
retries, rate limiting, pagination). OpenAire supplies the OpenAIRE query
dialect, typed filter models, response unwrapping, and pydantic models.

## Layout

```
src/bibliofabric/openaire/
  __init__.py           # Public exports (async + sync clients, resources, filters, models)
  _async/               # Single source of truth for I/O modules
    client.py           # OpenAireClient(BaseApiClient): auth resolution, two hosts,
                        # resources as cached properties, mailto on v4/ routes via _default_params
    resources.py        # GraphResource, entity resources, LinksResource, ScholixResource
                        # ResearchProductsResource.get and PersonsResource.get accept
                        # DOI- and ORCID-shaped ids, resolving through pids.value /
                        # originalId filters and raising NotFoundError on no match;
                        # batch_get_by_doi/batch_get_by_orcid take any Sequence[str];
                        # sparse fetches are batch_get(ids, select=[...]);
                        # ResearchProductsResource exposes relations(),
                        # iterate_relations(), and relation_types() over LinksResource;
                        # LinksResource.get/exists/batch_get raise ConfigurationError
                        # (relation records carry no id; use relations());
                        # ScholixResource routes link_provider queries to V2 and
                        # rejects date filters; DOI-shaped source_pid/target_pid
                        # normalize to the bare DOI before the request
  _sync/                # Generated sync twins (scripts/unasync.py; never edit by hand)
    client.py           # OpenAireSyncClient(BaseApiSyncClient)
    resources.py        # GraphSyncResource and the other XSyncResource twins
  config.py             # OpenAireSettings(BaseApiSettings), env prefix OPENAIRE_
  dialect.py            # GRAPH_DIALECT (max_page_size=100, offset cap 10_000, OR cap 50),
                        # LINKS_DIALECT and SCHOLIX_DIALECT (0-indexed, cap 99)
  filters.py            # V4 filter models -> one filter= expression; encode_filter_value
  unwrapper.py          # OpenAireUnwrapper (header/results/nextCursor), ScholixUnwrapper
  relations.py          # Static relation vocabulary & inverse lookup (RelationName, etc.)
  _helpers.py           # PID / ORCID extraction helpers for model computed fields
  models/               # Pydantic models aligned with Graph API 1.6.0 + Scholix V2/V3
```

Both hosts share credentials: `refresh_token` resolves to
`RefreshTokenAuth`, and `client_id` + `client_secret` resolve
to `ClientCredentialsAuth` against the Keycloak token endpoint (setting only one
raises `ConfigurationError`), otherwise `NoAuth`. An explicit `auth_strategy=`
strategy wins. The Scholix host runs on a second internal client throttled to
1 request per second.

Iteration over graph entities defaults to 100 per page
(`GRAPH_DIALECT.iterate_page_size`) and stops when the API stops returning
`nextCursor` or echoes the request cursor; the core handles both.

## Commands

Tooling is shared at the workspace root (see the root `AGENTS.md`). After
editing anything under `src/bibliofabric/openaire/_async/` or `tests/_async/`, regenerate
the sync twins:

```bash
uv run python scripts/unasync.py
uv run pytest packages/bibliofabric/tests/openaire
uv run ruff check packages/bibliofabric/src/bibliofabric/openaire
uv run ty check packages/bibliofabric/src/bibliofabric/openaire
```

To verify behavior against the real API, run the example scripts in
`packages/bibliofabric/examples/openaire/`.

Conventional commits, `uv` only, no AI attribution.

## Upstream behavior to remember

See `docs/openaire/upstream-quirks.md` for the full list. The ones that bite during
development: V4 `page_size` is capped at 100 (offset paging capped at
`max_offset=10_000`, OR lists capped at 50 values per field), Scholix
V3 silently ignores `linkProvider` (routed to V2) and `from_date`/`to_date`
filters raise `ConfigurationError` immediately (V3 returns zero rows and V2
ignores them), the links and Scholix routes silently truncate page sizes ≥ 100
to 10 results, pages there are not pinned, and V3 by-id paths 404 when the
`::` in identifiers is percent-encoded.

## Conventions (normative)

`docs/bibliofabric/writing-a-client.md` states the conventions every client
follows in its section "Conventions every client follows". The rules that
matter most for openaire, plus the openaire-specific ones:

- Base URLs: Graph `https://api.openaire.eu/graph` and Scholix
  `https://api.scholexplorer.openaire.eu`; the token endpoint is
  `https://aai.openaire.eu/auth/realms/openaire/protocol/openid-connect/token`.
- Sync twins are suffix style (`ScholixSyncResource`, `OpenAireSyncClient`);
  `scripts/unasync.py` derives them, so never edit `_sync/` by hand.
- Exports: client, sync twin, settings, resource classes and their twins,
  filter models, record models, and domain helpers (`relations.py`). No
  exceptions, `Page`, unwrappers, dialect objects, or the
  `GraphResource` base.
- Models are snake_case with the wire name as `alias`; convenience
  accessors are plain `@property` (never `@computed_field`).
- Use `unsupported_operation()` for unsupported entry points.
- Aggregations: `facets(*fields)` returns `{field: {value: count}}`; there
  is no `group_by` (deleted; it duplicated `facets`).
- `filters` is the first positional parameter, keyword-only everywhere else.
- Filter models keep `extra="allow"` so unknown upstream filters keep working.
- Helper visibility: pure helpers ship publicly only when a user needs them
  for model data the client does not precompute (openalex `reconstruct_abstract`);
  otherwise keep them private (`_helpers.py`).
