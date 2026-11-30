# Examples

Plain scripts against the live API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/figshare/quickstart.py
uv run python packages/bibliofabric/examples/figshare/files.py
```

`quickstart.py` searches datasets, fetches one record, and lists the
newest articles and collections; `files.py` lists the files of an article
and downloads a small one into a temporary directory.

No credentials are needed. Set the optional `FIGSHARE_API_TOKEN` (in the
environment or a `.env` file) to read private items.
