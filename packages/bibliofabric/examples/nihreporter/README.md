# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/nihreporter/quickstart.py
uv run python packages/bibliofabric/examples/nihreporter/projects_sync.py
```

`quickstart.py` searches projects with `ProjectFilters`, counts with a
second criterion, reads linked publications, and batches projects by
application id; `projects_sync.py` does the same work with the generated
sync client and a bounded `iterate()` harvest.

No credentials are needed. The client paces itself at the one request per
second the NIH RePORTER API site recommends; `NIHREPORTER_MAILTO` and the
other `NIHREPORTER_*` settings are optional.
