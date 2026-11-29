# Examples

Plain scripts against the live arXiv API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/arxiv/quickstart.py
uv run python packages/bibliofabric/examples/arxiv/arxiv_sync.py
uv run python packages/bibliofabric/examples/arxiv/query_builder.py
```

The API needs no credentials. arXiv asks for at most one request every
three seconds over one connection, and the client paces itself that way,
so each script takes a few seconds to finish.
