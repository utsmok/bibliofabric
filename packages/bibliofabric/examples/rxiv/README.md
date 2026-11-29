# Examples

Plain scripts against the live bioRxiv and medRxiv API. Run them from the
repository root:

```bash
uv run python packages/bibliofabric/examples/rxiv/quickstart.py
uv run python packages/bibliofabric/examples/rxiv/rxiv_sync.py
uv run python packages/bibliofabric/examples/rxiv/published_links.py
```

The API needs no credentials. One client serves both preprint servers;
pass ``server="medrxiv"`` where a method supports it.
