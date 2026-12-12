# Examples

Plain scripts against the live platform. Yiigle needs no credentials. Run
them from the repository root:

```bash
uv run python packages/bibliofabric/examples/yiigle/quickstart.py
uv run python packages/bibliofabric/examples/yiigle/sync_quickstart.py
```

- `quickstart.py` searches a Boolean query (reduced to the words Yiigle
  can search), prints the article page, and reads the facet counts of the
  same query.
- `sync_quickstart.py` runs one search with `YiigleSyncClient`.
