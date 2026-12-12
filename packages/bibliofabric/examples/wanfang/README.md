# Examples

Plain scripts against the live API. Wanfang requires an AppKey: subscribe
on the open platform (`https://ai.wfdata.com`), then export
`WANFANG_API_KEY`. Run them from the repository root:

```bash
WANFANG_API_KEY=... uv run python packages/bibliofabric/examples/wanfang/quickstart.py
WANFANG_API_KEY=... uv run python packages/bibliofabric/examples/wanfang/sync_quickstart.py
```

- `quickstart.py` searches a PQ expression sorted by citations, counts a
  field-scoped query, and fetches one document detail.
- `sync_quickstart.py` runs one search with `WanfangSyncClient`.
