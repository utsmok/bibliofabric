# Examples

Plain scripts against the current API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/osfpreprints/quickstart.py
uv run python packages/bibliofabric/examples/osfpreprints/preprints_sync.py
uv run python packages/bibliofabric/examples/osfpreprints/projects.py
```

`quickstart.py` shows preprint lookup, osfstorage file listing, filtered
search with `PreprintFilters`, a styled citation, the provider list, and
bounded iteration; `preprints_sync.py` does the same work with the
generated sync client, plus versions, subjects, licenses, and a provider
count; `projects.py` reads a project through its GUID and prints the
files of the project and its first components.

No credentials are needed. The client paces itself at one request per
second; `OSFPREPRINTS_API_KEY` (an OSF personal token) is optional and only
needed for private or moderation reads.
