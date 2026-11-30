# Examples

Plain scripts against the live VIAF API. The API needs no credentials. Run
them from the repository root:

```bash
uv run python packages/bibliofabric/examples/viaf/quickstart.py
uv run python packages/bibliofabric/examples/viaf/sync_quickstart.py   # sync client
```

The optional `VIAF_MAX_REQUESTS_PER_SECOND`, `VIAF_MAX_CONCURRENCY`, and
`VIAF_TIMEOUT` environment variables set the request pace; the defaults are
already polite (2 requests per second, 2 connections). Cluster ids are bare
numbers, for example `102333412` for the Jane Austen cluster.
