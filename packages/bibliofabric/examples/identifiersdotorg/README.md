# Examples

Plain scripts against the Identifiers.org resolution and registry APIs. No
credentials are needed; the client paces itself at one request per second.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/identifiersdotorg/quickstart.py
uv run python packages/bibliofabric/examples/identifiersdotorg/sync_quickstart.py
```

Both scripts download the full registry snapshot (about 2 MB) into a
temporary directory and read it back.
