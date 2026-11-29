# bibliofabric.arxiv

The Arxiv client (`bibliofabric.arxiv`) is a Python client for the [arXiv API](https://info.arxiv.org/help/api/). It searches arXiv and looks up papers by id through the query route, parses the Atom feeds into Pydantic models, and paces requests at one every three seconds over one connection, as the [arXiv terms of use](https://info.arxiv.org/help/api/tou.html) ask. It ships an async client and a generated sync twin with the same API.

## Install

```bash
uv add bibliofabric
```

Requires Python 3.12 or newer.

The Arxiv client ships in bibliofabric 0.9.0 and newer.

## Quick start

```python
from bibliofabric.arxiv import ArxivClient

async with ArxivClient() as client:
    paper = await client.query.get("1706.03762")
    paper.title, paper.version, paper.primary_category, paper.pdf_url

    page = await client.query.search("ti:transformer AND cat:cs.CL", page_size=5)
    page.total, [record.arxiv_id for record in page.results]
```

The sync twin `ArxivSyncClient` has the same methods without `await`.

## Examples

Runnable scripts live at
[packages/bibliofabric/examples/arxiv](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/arxiv):
`quickstart.py` (get, search, bounded iterate), `arxiv_sync.py` (the sync
client and batch lookups by id), and `query_builder.py` (clause, date
range, and combine helpers).

## Where to go next

- [Query](query.md) covers search syntax, paging, and lookups by id.
- [Upstream quirks](upstream-quirks.md) lists what the live API does differently from its documentation.
- The [API reference](reference.md) is generated from the source.
