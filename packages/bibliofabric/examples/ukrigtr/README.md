# Examples

Plain scripts against the live Gateway to Research API. The API needs no
credentials. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/ukrigtr/quickstart.py
uv run python packages/bibliofabric/examples/ukrigtr/project_outcomes.py
uv run python packages/bibliofabric/examples/ukrigtr/v3_quickstart.py
```

The optional `UKRIGTR_MAX_REQUESTS_PER_SECOND`, `UKRIGTR_MAX_CONCURRENCY`, and
`UKRIGTR_TIMEOUT` environment variables set the request pace; the defaults are
already polite.
