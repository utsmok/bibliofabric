# Examples

Plain scripts against the OpenAPC release family on Zenodo. The releases
are open access, so no credentials are needed; the client keeps the Zenodo
transport defaults (2 requests per second). Run them from the repository
root:

```bash
uv run python packages/bibliofabric/examples/openapc/releases.py
uv run python packages/bibliofabric/examples/openapc/releases.py --zip /tmp/openapc.zip  # downloads ~120 MB
```

`releases.py` lists the newest releases and resolves a pinned one; with
`--zip PATH` it also downloads the release archive of the pinned release
and counts the rows of each of the five CSVs inside it.
