# Examples

Plain scripts against the live NCBI E-utilities. The API works without
credentials; set `PUBMED_EMAIL` so NCBI can contact you, and
`PUBMED_API_KEY` for the 10 req/s tier. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/pubmed/quickstart.py
uv run python packages/bibliofabric/examples/pubmed/records_sync.py   # sync client
```

The optional `PUBMED_MAX_REQUESTS_PER_SECOND`, `PUBMED_MAX_CONCURRENCY`, and
`PUBMED_TIMEOUT` environment variables set the request pace; the default
already honors the keyless limit of 3 requests per second.
