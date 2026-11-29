# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/openalex/quickstart.py
uv run python packages/bibliofabric/examples/openalex/sync_quickstart.py
uv run python packages/bibliofabric/examples/openalex/search_and_iterate.py   # iteration past the first page needs an API key
uv run python packages/bibliofabric/examples/openalex/batch_and_citations.py
```

The quickstart and sync scripts stay inside one cursor page, so they run
without a key. Set `OPENALEX_API_KEY` for unbounded iteration and the higher
daily budget; see the docs index for what a key unlocks.
