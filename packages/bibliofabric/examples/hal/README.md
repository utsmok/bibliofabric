# Examples

Plain scripts against the live HAL API. The API needs no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/hal/quickstart.py
uv run python packages/bibliofabric/examples/hal/referentials.py
uv run python packages/bibliofabric/examples/hal/sync_quickstart.py   # sync client
```

The optional `HAL_MAX_REQUESTS_PER_SECOND`, `HAL_MAX_CONCURRENCY`, and
`HAL_TIMEOUT` environment variables set the request pace; the defaults are
already polite (3 requests per second). Document ids accept the HAL
identifier form (`hal-03923934`), a DOI, a numeric `docid`, or a record URL.
