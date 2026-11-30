# Examples

Plain scripts against the current API. The archive API needs no credentials,
and the anonymous limit is 120 requests per hour. Run them from the
repository root:

```bash
uv run python packages/bibliofabric/examples/softwareheritage/quickstart.py
uv run python packages/bibliofabric/examples/softwareheritage/sync_quickstart.py   # sync client
```

- `quickstart.py` reads the latest visit of an origin, one page of its snapshot branches, and runs an origin search.
- `sync_quickstart.py` walks the first origins with `SoftwareHeritageSyncClient` and checks one content SWHID with `known.check`.

Both scripts set `max_requests_per_second=0.5`, so each archive call waits 2 seconds. A full anonymous run of `quickstart.py` takes about 6 seconds.
