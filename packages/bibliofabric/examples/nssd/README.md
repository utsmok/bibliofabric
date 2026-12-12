# Examples

Plain scripts against the live portal. NSSD needs no credentials. Run them
from the repository root:

```bash
uv run python packages/bibliofabric/examples/nssd/quickstart.py
uv run python packages/bibliofabric/examples/nssd/sync_quickstart.py
```

- `quickstart.py` searches a Boolean query, counts a hand-written
  expression, and iterates a small result set.
- `sync_quickstart.py` runs one search with `NssdSyncClient`.
