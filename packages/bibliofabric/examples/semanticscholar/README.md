# Examples

Plain scripts against the live Semantic Scholar API. Run them from the
repository root:

```bash
uv run python packages/bibliofabric/examples/semanticscholar/quickstart.py
uv run python packages/bibliofabric/examples/semanticscholar/batch_and_citations.py
uv run python packages/bibliofabric/examples/semanticscholar/sync_quickstart.py
uv run python packages/bibliofabric/examples/semanticscholar/snippet_search.py   # needs a key
```

Set `SEMANTICSCHOLAR_API_KEY` (or a root `.env` with the same variable) to
move off the shared anonymous pool; the client reads it on its own. The
first three scripts also run without a key, but the shared pool may answer
429 when it is busy. `snippet_search.py` needs a key with snippet access.
