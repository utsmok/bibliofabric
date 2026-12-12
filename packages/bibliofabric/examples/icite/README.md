# Examples

Plain scripts against the current API. The iCite API needs no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/icite/quickstart.py
uv run python packages/bibliofabric/examples/icite/sync_quickstart.py
```

- `quickstart.py` fetches one publication and batches three PMIDs, one of
  them unknown to iCite, to show how the batch result drops it.
- `sync_quickstart.py` does the same with `ICiteSyncClient` for scripts,
  notebooks, and threads.
