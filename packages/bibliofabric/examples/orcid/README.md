# Examples

Plain scripts against the ORCID Public API. Run them from the repository
root:

```bash
uv run python packages/bibliofabric/examples/orcid/quickstart.py
uv run python packages/bibliofabric/examples/orcid/works_detail.py
uv run python packages/bibliofabric/examples/orcid/sync_quickstart.py
```

No credentials are needed; reads work anonymously. Set
`ORCID_ACCESS_TOKEN` (or `ORCID_CLIENT_ID` and `ORCID_CLIENT_SECRET`, and
the client mints the token itself) to lift the daily read quota from
25,000 to 100,000. The client reads these variables from the environment
on its own.
