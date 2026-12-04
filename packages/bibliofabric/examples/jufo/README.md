# Examples

Plain scripts against the current API. The JUFO API needs no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/jufo/quickstart.py
uv run python packages/bibliofabric/examples/jufo/sync_quickstart.py
uv run python packages/bibliofabric/examples/jufo/v2_quickstart.py
uv run python packages/bibliofabric/examples/jufo/sync_v2_quickstart.py
uv run python packages/bibliofabric/examples/jufo/read_dump.py massa.json.zip
```

- `quickstart.py` fetches one channel, searches journals by name, looks up
  book publishers by ISBN prefix, and resolves a conference abbreviation.
- `sync_quickstart.py` runs the same shape of calls with `JufoSyncClient`.
- `v2_quickstart.py` searches the v2 routes, whose hits are full records,
  fetches one channel by id, and reads the self-archiving license fields.
- `sync_v2_quickstart.py` runs the same v2 calls with `JufoSyncClient`.
- `read_dump.py` reads a downloaded nightly dump zip offline and counts
  the channels by type and level. Save
  `https://jufo-rest.csc.fi/v1.1/massa.json.zip` yourself and pass its
  path as the only argument.

The client paces itself to 2 requests per second by default, so a run of
the quickstart takes a few seconds.
