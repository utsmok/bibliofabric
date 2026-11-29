# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/crossref/quickstart.py
uv run python packages/bibliofabric/examples/crossref/batch_and_scopes.py
```

No credentials are needed. Set `CROSSREF_MAILTO` (or a root `.env` with
`CROSSREF_MAILTO=you@example.org`) to land in the polite pool with higher
rate limits; `CROSSREF_PLUS_TOKEN` switches to Metadata Plus. The client
reads both from the environment on its own.
