# Examples

Plain scripts against the live re3data API. Run them from the repository
root:

```bash
uv run python packages/bibliofabric/examples/re3data/quickstart.py
uv run python packages/bibliofabric/examples/re3data/sync_quickstart.py
```

The API needs no credentials. re3data publishes no rate limit and the
client paces itself at two requests per second on one connection, so each
script finishes in a few seconds.
