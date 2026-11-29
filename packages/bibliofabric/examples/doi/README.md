# Examples

Plain scripts against doi.org. No credentials are needed. Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/doi/quickstart.py
uv run python packages/bibliofabric/examples/doi/sync_quickstart.py
uv run python packages/bibliofabric/examples/doi/formats.py
```

`quickstart.py` uses the async client: the registration agency of a DOI (batched, including an unknown one), its CSL JSON metadata, and its landing page. `sync_quickstart.py` does the same with the generated `DoiSyncClient`: the handle record behind a DOI, the resolver's 302 redirect, and the redirect targets. `formats.py` negotiates one Crossref DOI and one DataCite DOI into CSL JSON, BibTeX, DataCite JSON, schema.org JSON-LD, and RIS.

Every DOI argument accepts the bare name, a `https://doi.org/` URL, or a `doi:` prefix. Optional settings (`DOI_TIMEOUT`, `DOI_MAX_REQUESTS_PER_SECOND`, `DOI_FOLLOW_REDIRECTS`) come from the environment; the defaults pace requests at a courtesy 2 per second.
