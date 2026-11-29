# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/zenodo/quickstart.py
uv run python packages/bibliofabric/examples/zenodo/files.py
uv run python packages/bibliofabric/examples/zenodo/oaipmh.py
uv run python packages/bibliofabric/examples/zenodo/records_sync.py
```

`quickstart.py` shows record search, `get()`, and bounded iteration;
`files.py` lists a record's files and downloads a small one into a
temporary directory; `oaipmh.py` walks the OAI-PMH endpoint; and
`records_sync.py` does the same work as `quickstart.py` with the
generated sync client.

No credentials are needed. Set the optional `ZENODO_API_TOKEN` to raise
the anonymous page size cap from 25 to 100.
