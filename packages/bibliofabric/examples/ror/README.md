# Examples

Plain scripts against the current API. The ROR API needs no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/ror/quickstart.py
uv run python packages/bibliofabric/examples/ror/affiliation_matching.py
uv run python packages/bibliofabric/examples/ror/dumps.py   # sync client; lists dumps without downloading
```

- `quickstart.py` fetches one organization, runs a filtered search, and iterates a bounded result set.
- `affiliation_matching.py` matches free-text affiliation strings and looks up records by FundRef DOI.
- `dumps.py` lists the ROR data dumps on Zenodo with `RorSyncClient`, without downloading them.

Requests to Zenodo are paced at one every 2 seconds by default, so the dump listing takes a few seconds.
