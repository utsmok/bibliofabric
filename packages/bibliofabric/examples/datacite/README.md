# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/datacite/quickstart.py
uv run python packages/bibliofabric/examples/datacite/dois_sync.py
uv run python packages/bibliofabric/examples/datacite/rest_vs_graphql.py
```

`quickstart.py` shows DOI lookup, search with `DoiFilters`, and bounded
cursor iteration; `dois_sync.py` does the same work with the generated
sync client; and `rest_vs_graphql.py` reads one DOI through both the REST
and the GraphQL API.

No credentials are needed. The client paces itself below the anonymous
limit of 500 requests per 5 minutes; `DATACITE_MAILTO` and the other
`DATACITE_*` settings are optional.
