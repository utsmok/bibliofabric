# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/openaire/quickstart.py
uv run python packages/bibliofabric/examples/openaire/sync_quickstart.py
uv run python packages/bibliofabric/examples/openaire/batch_and_fields.py
uv run python packages/bibliofabric/examples/openaire/links_and_scholix.py
uv run python packages/bibliofabric/examples/openaire/check_filters.py
```

All scripts work anonymously. For the registered-service quota, set
`OPENAIRE_CLIENT_ID` and `OPENAIRE_CLIENT_SECRET` (or `OPENAIRE_REFRESH_TOKEN`
instead); the client reads these variables itself. `OPENAIRE_MAILTO` adds a
contact address to Graph V4 requests. See the docs index for the auth details.
