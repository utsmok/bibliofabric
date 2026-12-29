# Examples

Plain scripts against a live DSpace 7 installation. Public reads need no
credential; set `DSPACE_BASE_URL` to the installation, for example
`https://dspace.mit.edu`. Run them from the repository root:

```bash
DSPACE_BASE_URL=https://dspace.mit.edu uv run python packages/bibliofabric/examples/dspace/quickstart.py
DSPACE_BASE_URL=https://dspace.mit.edu uv run python packages/bibliofabric/examples/dspace/sync_quickstart.py   # sync client; downloads the smallest file into a temporary folder
```

- `quickstart.py` reads the handle out of a landing page URL, finds the item behind it, lists its bundles, and lists the files of its `ORIGINAL` bundle with size and checksum.
- `sync_quickstart.py` does the lookup with `DspaceSyncClient` and downloads the smallest file, then compares its md5 with the declared checksum.

The handle in the scripts belongs to `dspace.mit.edu`; change it when you point at another installation. `DSPACE_MAX_REQUESTS_PER_SECOND` (default 1) and `DSPACE_MAX_CONCURRENCY` (default 5) set the pace.
