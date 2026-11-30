# Examples

Plain scripts against the HK-dir kanalregister DBH API. The routes need no
credentials; the client paces itself to one request per second. Run them
from the repository root:

```bash
uv run python packages/bibliofabric/examples/hkdir/quickstart.py
uv run python packages/bibliofabric/examples/hkdir/snapshot.py            # temp dir
uv run python packages/bibliofabric/examples/hkdir/snapshot.py --keep DIR # keep the files
```

`snapshot.py` downloads all four tables (about 55 MB in total) and counts
the parsed rows; `quickstart.py` stays small.
