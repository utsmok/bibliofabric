# Examples

Plain scripts against the Mir@bel API. No route needs credentials; a partner
key is needed only for the `/mes/` routes and partner-scoped fields. Run them from
the repository root:

```bash
uv run python packages/bibliofabric/examples/mirabel/quickstart.py
uv run python packages/bibliofabric/examples/mirabel/sync_quickstart.py
```

The client paces itself at one request per second by default, half of the
documented limit of two requests per second.
