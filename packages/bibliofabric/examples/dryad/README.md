# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/dryad/quickstart.py
uv run python packages/bibliofabric/examples/dryad/reports_and_files.py
```

`quickstart.py` shows dataset search, `get()` by DOI spelling, versions,
and the files of one version; `reports_and_files.py` lists the scheduled
reports, downloads one as CSV, and looks files up by digest.

No credentials are needed for these scripts. Set `DRYAD_CLIENT_ID` and
`DRYAD_CLIENT_SECRET` (from a Dryad account's Applications page) to use
the download routes, which answer 401 without a token (large version
zips answer 405 before the token check). The report index can answer an
empty list, and the report route has answered 404 in the past;
`reports_and_files.py` prints both cases instead of failing.
