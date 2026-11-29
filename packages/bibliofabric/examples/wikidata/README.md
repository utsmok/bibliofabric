# Examples

Plain scripts against the live Wikidata APIs. No credentials are needed.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/wikidata/quickstart.py
uv run python packages/bibliofabric/examples/wikidata/external_ids.py
uv run python packages/bibliofabric/examples/wikidata/entity_sync.py   # sync client
```

The optional `WIKIDATA_MAX_REQUESTS_PER_SECOND` and `WIKIDATA_TIMEOUT`
environment variables set the request pace; the defaults already follow
Wikidata's etiquette guides (serial requests, one SPARQL query every two
seconds).
