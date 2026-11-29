# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run packages/bibliofabric/examples/openalex/quickstart.py
uv run packages/bibliofabric/examples/openalex/search_and_iterate.py   # iteration needs an API key
uv run packages/bibliofabric/examples/openalex/batch_and_citations.py
```

Set `OPENALEX_API_KEY` for cursor paging and budget checks; see the docs index for what a key unlocks.
