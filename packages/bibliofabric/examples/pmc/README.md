# Examples

Plain scripts against the live hosts. Neither the ID Converter nor the Open
Data bucket needs credentials. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/pmc/quickstart.py
uv run python packages/bibliofabric/examples/pmc/sync_quickstart.py   # sync client; downloads one XML into a temporary folder
```

- `quickstart.py` resolves three DOIs through the ID Converter (one is not in PMC), lists the versions of an article, and reads its manifest and object listing in the bucket.
- `sync_quickstart.py` does the lookups with `PmcSyncClient` and downloads one article XML, checking the md5 the manifest declares.

The ID Converter asks every caller for a `tool` and an `email`. Set `PMC_EMAIL` (or `PMC_MAILTO`) to send one; without it the converter answers and adds a warning to `request.warnings`, which `client.articles.last_warnings` reports. `PMC_MAX_REQUESTS_PER_SECOND` (default 3) and `PMC_MAX_CONCURRENCY` (default 5) set the pace on each host.
