# Examples

Plain scripts against the current API. The OLS4 API needs no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/ols/quickstart.py
uv run python packages/bibliofabric/examples/ols/sync_quickstart.py   # sync client
```

- `quickstart.py` searches terms for a label, runs a select query, and
  reads one term by IRI with its synonyms.
- `sync_quickstart.py` runs the same lookups with `OlsSyncClient`.

Requests are paced at 5 per second by default, so each script takes a few
seconds.
