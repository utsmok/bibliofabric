# Examples

Plain scripts against the DBLP search API. Every route is public, so no
credentials are needed; the client paces itself at the one request per
second that DBLP asks for. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/dblp/quickstart.py
uv run python packages/bibliofabric/examples/dblp/sync_quickstart.py
```

DBLP fronts its servers with an Anubis proof-of-work challenge for first
contact. When a browser has visited https://dblp.org recently, the issued
cookie lets the scripts through; otherwise the first call returns the
challenge page instead of JSON. See `docs/dblp/upstream-quirks.md`.
