# Examples

Plain scripts against the live API. Every NASA ADS route needs a token; put
it in a `.env` file as `NASADS_API_TOKEN=...` (or export it) and run from
the repository root:

```bash
uv run python packages/bibliofabric/examples/nasads/quickstart.py
uv run python packages/bibliofabric/examples/nasads/export_records.py
uv run python packages/bibliofabric/examples/nasads/metrics.py
uv run python packages/bibliofabric/examples/nasads/libraries.py
```

Get a token at https://ui.adsabs.harvard.edu/user/settings/token. ADS meters
daily quotas per endpoint (about 100 bigquery requests per day); the export
script spends one bigquery request.
