# Examples

Plain scripts against the live lobid-gnd API. The API needs no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/lobidgnd/quickstart.py
uv run python packages/bibliofabric/examples/lobidgnd/reconcile_names.py
```

The optional `LOBIDGND_MAX_REQUESTS_PER_SECOND`, `LOBIDGND_MAX_CONCURRENCY`,
and `LOBIDGND_TIMEOUT` environment variables set the request pace; the
defaults (2 requests per second, concurrency 2) are already polite. lobid
asks for a descriptive, stable `User-Agent`; pass `mailto=` when you build
the client for serious use.
