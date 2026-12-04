# Open Library examples

Runnable scripts for the `bibliofabric.openlibrary` client. Both scripts run
against the live Open Library read API; the API needs no credentials, and the
`mailto=` argument puts your contact address into the `User-Agent` the client
sends.

| Script | What it shows |
|---|---|
| `quickstart.py` | Work record lookup, filtered work search, author search, the works of an author, an ISBN lookup, a subject page, and a covers URL, with the async client. |
| `sync_quickstart.py` | The same calls with the generated `OpenLibrarySyncClient`. |

Run from the repository root:

```bash
uv run python packages/bibliofabric/examples/openlibrary/quickstart.py
uv run python packages/bibliofabric/examples/openlibrary/sync_quickstart.py
```

Set your own address in the `mailto=` call of each script before running.
