# Examples

Plain scripts against the RAiD Federation API. No credentials are needed. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/raid/quickstart.py
uv run python packages/bibliofabric/examples/raid/sync_quickstart.py
```

`quickstart.py` uses the async client: a keyword search, an organisation filter, a single RAiD lookup, a prefix listing, and the service point directory. `sync_quickstart.py` does the same with the generated `RaidSyncClient`, and shows the incremental sync pattern: keep `sources.syncFrom` from a crawl and pass it as `updated_since` on the next one.

Every handle argument accepts the bare `prefix/suffix` path or a full `https://raid.org/` URL. Optional settings (`RAID_TIMEOUT`, `RAID_MAX_REQUESTS_PER_SECOND`) come from the environment; the defaults pace requests at a courtesy 2 per second, because the API enforces no rate limit and asks for sequential paging.
