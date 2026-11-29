# Examples

Plain scripts against the live OpenCitations APIs. No credentials are needed. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/opencitations/quickstart.py
uv run python packages/bibliofabric/examples/opencitations/sync_quickstart.py
uv run python packages/bibliofabric/examples/opencitations/sparql.py
```

`quickstart.py` uses the async client: the incoming citations of a DOI, its citation count, and its Meta metadata. `sync_quickstart.py` does the same with the generated `OpenCitationsSyncClient`. `sparql.py` queries the SPARQL endpoints of both datasets.

Neither API pages, so the scripts print the first rows of the complete answer. Optional pacing settings (`OPENCITATIONS_MAX_REQUESTS_PER_SECOND`, `OPENCITATIONS_MAX_CONCURRENCY`) come from the environment; the defaults already match the documented limit of 180 requests per minute.
