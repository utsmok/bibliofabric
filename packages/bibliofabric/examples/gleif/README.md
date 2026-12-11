# GLEIF examples

Scripts against the live GLEIF API (`https://api.gleif.org/api/v1/`). No
credentials needed; the client paces itself under the 60 requests per
minute budget.

- `quickstart.py`: fetch one LEI record, search German banks, walk the
  parent and child relationships, and iterate Liechtenstein records.
- `sync_quickstart.py`: the same with `GleifSyncClient`, plus a CSV
  export through the export service.

Run from the repository root:

```bash
uv run python packages/bibliofabric/examples/gleif/quickstart.py
uv run python packages/bibliofabric/examples/gleif/sync_quickstart.py
```
