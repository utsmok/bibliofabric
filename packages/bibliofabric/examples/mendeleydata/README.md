# Examples

Plain scripts against the live API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/mendeleydata/quickstart.py
```

`quickstart.py` looks a dataset up by both DOI forms, lists the files of an
older version, reads the registered snapshot, the usage counts, and the
tenant of the dataset. It sends seven requests.

No credentials are needed. The public API publishes no rate limit; the
client keeps two requests per second by default.
