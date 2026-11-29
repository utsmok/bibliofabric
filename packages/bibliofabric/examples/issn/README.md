# Examples

Plain scripts against the ISSN Portal. All wrapped routes are free and need
no credentials; the client paces itself at one request per second. Run them
from the repository root:

```bash
uv run python packages/bibliofabric/examples/issn/quickstart.py
uv run python packages/bibliofabric/examples/issn/issn_l_resolution.py
uv run python packages/bibliofabric/examples/issn/ltwa_abbreviations.py
uv run python packages/bibliofabric/examples/issn/sync_quickstart.py
```

`issn_l_resolution.py` touches the ISSN-L table only with `--table PATH`;
that zip is about 27 MB and downloads once, then serves as a local lookup.
