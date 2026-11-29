# Examples

Plain scripts against the live Europe PMC API. The API needs no credentials.
Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/europepmc/quickstart.py
uv run python packages/bibliofabric/examples/europepmc/article_citations.py
uv run python packages/bibliofabric/examples/europepmc/fulltext_sync.py   # sync client
```

The optional `EUROPEPMC_MAX_REQUESTS_PER_SECOND`, `EUROPEPMC_MAX_CONCURRENCY`,
and `EUROPEPMC_TIMEOUT` environment variables set the request pace; the
defaults are already polite. Article ids use the `SOURCE:ID` form, for
example `MED:23903748` or `PMC:PMC4221854`.
