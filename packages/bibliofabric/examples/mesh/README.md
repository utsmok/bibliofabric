# Examples

Plain scripts against the current API. The MeSH RDF API needs no
credentials. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/mesh/quickstart.py
uv run python packages/bibliofabric/examples/mesh/sync_quickstart.py   # sync client
```

- `quickstart.py` looks up descriptors by label, lists allowed qualifiers,
  fetches one record, and runs one SPARQL query.
- `sync_quickstart.py` runs the same lookups with `MeshSyncClient`, plus a
  `details` overview and a SPARQL query in CSV form.

Requests are paced at 2 per second by default, so each script takes a few
seconds.
