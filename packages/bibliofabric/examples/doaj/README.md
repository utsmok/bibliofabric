# Examples

Plain scripts against the DOAJ API v4. The search routes need no
credentials; the client paces itself at half of the documented rate limit.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/doaj/quickstart.py
uv run python packages/bibliofabric/examples/doaj/journal_check.py
uv run python packages/bibliofabric/examples/doaj/sync_quickstart.py
uv run python packages/bibliofabric/examples/doaj/download_journal_csv.py  # downloads only with --csv
```

`download_journal_csv.py` fetches the full journal CSV (about 26 MB) only
when you pass `--csv PATH`; the other scripts stay small.
