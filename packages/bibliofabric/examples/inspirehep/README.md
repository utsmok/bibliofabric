# bibliofabric.inspirehep examples

Scripts that run against the live INSPIRE-HEP API. The API needs no
credentials, so no `.env` entries are required.

- `quickstart.py`: get one literature record, search with a sort order,
  fetch a BibTeX rendering, batch-fetch records by recid, resolve an ORCID
  iD to an author record, and iterate experiments.
- `citations.py`: list the records that cite one paper, iterate citation
  summaries, and render the record as BibTeX, LaTeX (EU), and CV HTML.

Run them from the repository root:

```bash
uv run python packages/bibliofabric/examples/inspirehep/quickstart.py
uv run python packages/bibliofabric/examples/inspirehep/citations.py
```

The client paces itself to 2 requests per second, inside the documented
limit of 15 requests per 5 seconds per IP; each script finishes in well
under a minute.
