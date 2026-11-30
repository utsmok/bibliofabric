# Examples

Plain scripts against live landing pages and doi.org. No credentials are
needed. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/signposting/quickstart.py
uv run python packages/bibliofabric/examples/signposting/sync_quickstart.py
```

`quickstart.py` uses the async client: the signposting of a Dataverse
dataset DOI (identifier, content files, license, metadata formats) and of a
Zenodo record landing page with its link set document.
`sync_quickstart.py` does the same with the generated
`SignpostingSyncClient` for a Zenodo record.

Optional settings (`SIGNPOSTING_TIMEOUT`,
`SIGNPOSTING_MAX_REQUESTS_PER_SECOND`, `SIGNPOSTING_MAILTO`) come from the
environment; the defaults pace requests at 2 per second.
