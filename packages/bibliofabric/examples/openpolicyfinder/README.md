# Examples

Plain scripts against the live API. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/openpolicyfinder/quickstart.py
uv run python packages/bibliofabric/examples/openpolicyfinder/ids_walk.py
```

`quickstart.py` looks up one journal by ISSN, searches publisher policies,
lists repositories, and counts funders. `ids_walk.py` reads the CSV id
directory and fetches one full repository record.

Every Open Policy Finder route needs an API key. Set
`OPENPOLICYFINDER_API_KEY` in the environment or a `.env` file in the
repository root (see the Jisc page on requesting a key). The data is
licensed CC BY-NC-ND 4.0, so the API is for non-commercial use. The client
sends no pace limit by default; Jisc publishes no rate budget.
