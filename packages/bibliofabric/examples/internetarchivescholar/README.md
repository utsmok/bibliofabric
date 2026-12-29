# Examples

Plain scripts against the live API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/internetarchivescholar/quickstart.py
uv run python packages/bibliofabric/examples/internetarchivescholar/sync_quickstart.py
```

`quickstart.py` reads the release behind a DOI (upper-case on purpose, to
show the lower-casing), its work, journal and files, asks for the archived
copy, shows the two misses of the full-text route, and downloads the copy
into a temporary directory. It sends eight requests to
`scholar.archive.org` and one to `web.archive.org`, which waits up to 8
seconds in its own rate class.

`sync_quickstart.py` makes the same calls without `async`: one release by
DOI, its work, and the full-text lookup that reads the 302 `Location`. It
sends three requests.

No credentials are needed. The source publishes no rate limit; the client
keeps one request per second.
