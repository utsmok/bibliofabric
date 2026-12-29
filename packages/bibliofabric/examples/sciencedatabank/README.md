# Examples

Plain scripts against the live hosts. Neither scidb.cn nor DataCite needs
credentials. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/sciencedatabank/quickstart.py
uv run python packages/bibliofabric/examples/sciencedatabank/sync_quickstart.py   # sync client; downloads one spreadsheet into a temporary folder
```

- `quickstart.py` resolves `10.57760/sciencedb.018bv` to its dataSetId and version and prints the folders and files of that version.
- `sync_quickstart.py` lists the files of `10.57760/sciencedb.01gqh` with `ScienceDataBankSyncClient` and downloads its one spreadsheet, checking the md5 the listing declares.

`SCIENCEDATABANK_MAX_REQUESTS_PER_SECOND` (default 5) and `SCIENCEDATABANK_MAX_CONCURRENCY` (default 4) set the pace.
