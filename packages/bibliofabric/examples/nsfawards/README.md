# Examples

Plain scripts against the live NSF award APIs. The APIs need no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/nsfawards/quickstart.py
uv run python packages/bibliofabric/examples/nsfawards/export_years.py   # sync client
```

The optional `NSFAWARDS_MAX_REQUESTS_PER_SECOND`, `NSFAWARDS_MAX_CONCURRENCY`, and
`NSFAWARDS_TIMEOUT` environment variables set the request pace; the defaults are
already polite. The export script writes the downloaded archive into the
working directory; a historical year is a few kilobytes, while a recent
year is over 150 MB.
