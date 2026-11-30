# Examples

Plain scripts against the Harvard Dataverse. Run them from the
repository root:

```bash
uv run python packages/bibliofabric/examples/dataverse/quickstart.py
uv run python packages/bibliofabric/examples/dataverse/files.py
```

`quickstart.py` searches datasets, fetches one with the numeric id,
reads its typed metadata fields, and asks the server for its version
and dataset count. `files.py` lists the files of one dataset version
and streams the smallest one into a temporary directory.

No credentials are needed. Set the optional `DATAVERSE_API_KEY` to read
unpublished or restricted data, and pass `base_url=` (or
`DATAVERSE_BASE_URL`) to point the client at another Dataverse
installation.
