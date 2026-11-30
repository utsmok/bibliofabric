# Examples

Plain scripts against the current API. `CORE_API_KEY` (optional, from the
environment or a `.env` file) raises the request quota; the API also
answers keyless requests. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/core/quickstart.py
uv run python packages/bibliofabric/examples/core/providers_and_discovery.py   # sync client
```

- `quickstart.py` searches works, reads one work and its stats, and counts a second query.
- `providers_and_discovery.py` lists data providers, runs the POST search variant, calls the discovery and recommendation endpoints, and saves one raw output record.

No live check ran while building this client; if a script fails against
the live API, the route contract may have drifted from the published
document.
