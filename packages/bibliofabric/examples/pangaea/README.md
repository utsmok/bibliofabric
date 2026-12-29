# Examples

Plain scripts against the live hosts. PANGAEA needs no credential. Run them
from the repository root:

```bash
uv run python packages/bibliofabric/examples/pangaea/quickstart.py
uv run python packages/bibliofabric/examples/pangaea/sync_quickstart.py   # sync client; downloads a table and a zip into a temporary folder
```

- `quickstart.py` reads the JSON-LD record of a table dataset, lists its
  downloadable renditions, searches the index for datasets, and reads the
  moratorium end date of a restricted dataset through the OAI-PMH provider.
- `sync_quickstart.py` does the lookups with `PangaeaSyncClient`, prints a
  citation in BibTeX, and downloads a table and the zip of a publication
  series.

`PANGAEA_MAX_REQUESTS_PER_SECOND` (default 2) and `PANGAEA_MAX_CONCURRENCY`
(default 5) set the pace. `PANGAEA_TOKEN` (a PANGAEA session token) is only
needed to download datasets under moratorium that belong to that login.
