---
title: Semantic Scholar
---

# Semantic Scholar

The Semantic Scholar client (`bibliofabric.semanticscholar`) is a Python client for the [Semantic Scholar Academic Graph API](https://api.semanticscholar.org/api-docs/graph), the [Recommendations API](https://api.semanticscholar.org/api-docs/recommendations), and the [Datasets API](https://api.semanticscholar.org/api-docs/datasets). It covers papers, authors, citations, recommendations, patents, snippets, and the weekly dataset releases. Every call returns a typed Pydantic model, and the client paces itself at 1 request per second. It ships an async client and a generated sync twin with the same API. Install follows the [setup guide](../guide/setup.md).

## Credentials

The API key is optional. Request one through [the Semantic Scholar key form](https://www.semanticscholar.org/product/api#api-key-form), export it as `SEMANTICSCHOLAR_API_KEY`, and the client sends it as an `x-api-key` header, which moves you from the shared anonymous pool to your own 1 request per second allocation. A value that is blank after trimming counts as no key. Without a key you share one pool with every other anonymous caller, and any request may answer HTTP 429. You can also pass the key directly with `SemanticScholarClient(api_key="...")`, and `mailto="you@example.org"` sets the contact address in the `User-Agent`; an explicit argument overrides the environment. See [settings](../guide/settings.md) for the `SEMANTICSCHOLAR_` variables.

## Quick start

```python
import asyncio

from bibliofabric.semanticscholar import SemanticScholarClient


async def main():
    async with SemanticScholarClient() as client:
        paper = await client.papers.get(
            "DOI:10.1038/nature12373",
            select=["title", "year", "citationCount"],
        )
        print(paper.title, paper.year, paper.citation_count)

        papers = await client.papers.batch_get(
            ["DOI:10.1038/nature12373", "ARXIV:2106.15928"],
            select=["title", "year"],
        )
        print(len(papers), [p.year for p in papers.values()])


asyncio.run(main())
```

`get()` accepts every documented paper id form (`DOI:`, `ARXIV:`, `PMID:`, `CorpusId:`, and others) plus DOI resolver URLs and semanticscholar.org paper URLs, which reduce to their trailing id. Without `select` the API answers the paper id only, so the examples select fields. `select` names the returned fields with the API's own names and travels as the `fields` query parameter. `batch_get()` fetches up to 500 papers per POST and returns a dict keyed by the requested id; unknown ids answer `null` and are dropped. The script prints:

```text
Nanometer scale thermometry in a living cell 2013 1847
2 [2013, 2021]
```

## Sync quick start

`SemanticScholarSyncClient` is generated from the async source and takes the same calls without `async`:

```python
from bibliofabric.semanticscholar import SemanticScholarSyncClient

with SemanticScholarSyncClient() as client:
    paper = client.papers.get(
        "DOI:10.1038/nature12373",
        select=["title", "year", "citationCount"],
    )
    print(paper.title, paper.year, paper.citation_count)

    papers = client.papers.batch_get(
        ["DOI:10.1038/nature12373", "ARXIV:2106.15928"],
        select=["title", "year"],
    )
    print(len(papers), [p.year for p in papers.values()])
```

The output is the same as the async script. When to use which client is covered in [async or sync](../guide/async-sync.md).

## What the client offers

| Attribute | Returns | Common methods | Client-specific methods |
|---|---|---|---|
| `client.papers` | `Paper` | `get`, `search`, `iterate`, `collect`, `first`, `count`, `exists`, `batch_get` | `bulk_search()`, `bulk_iterate()`, `citations()`, `references()`, `authors()`, `autocomplete()`, `search_match()` |
| `client.authors` | `Author` | `get`, `search`, `iterate`, `collect`, `first`, `count`, `exists`, `batch_get` | `papers()` lists an author's papers |
| `client.recommendations` | `Paper` | None of the common methods | `for_paper()`, `for_list()` |
| `client.datasets` | `Release`, `DatasetMetadata` | None of the common methods | `releases()`, `release()`, `dataset()`, `diffs()` |
| `client.snippets` | `SnippetSearchResult` | None of the common methods | `search()` |
| `client.patents` | `Patent` | `get`, `search`, `iterate`, `collect`, `first`, `count`, `exists` | `outbound_citations()`; `batch_get` is disabled |

`iterate()` and `collect()` on papers and authors follow the bulk continuation tokens by default, so a harvest is not capped at the 10,000-record window of the relevance search; pass `via="search"` to page offsets instead. Models use snake_case field names (`paper_id`, `citation_count`) and also accept the API's camelCase wire names. Paper and author searches accept the typed `PaperSearchFilters` (`min_citation_count`, `year`, and so on). Errors and the shared-pool 429s are covered in [errors](../guide/errors.md).

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/semanticscholar](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/semanticscholar):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/semanticscholar/quickstart.py) fetches a paper, searches, and iterates a bounded result stream.
- [`batch_and_citations.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/semanticscholar/batch_and_citations.py) runs a batch lookup and walks the citation graph around one seed paper.
- [`snippet_search.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/semanticscholar/snippet_search.py) runs snippet search, which needs a key with snippet access.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/semanticscholar/sync_quickstart.py) does the same calls with the sync twin.

## Next

- [Papers](usage/papers.md): the id forms, search, bulk search, batch, and the citation graph.
- [Upstream quirks](upstream-quirks.md): key-gated fields, batch shapes, and the contended anonymous pool.
- The [API reference](reference.md), generated from the source.
