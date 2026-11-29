# Papers

`client.papers` talks to the `/paper` routes and returns `Paper` models. Later blocks on this page reuse the `client` created here.

```python
import asyncio

from bibliofabric.semanticscholar import SemanticScholarClient

client = SemanticScholarClient()

paper = await client.papers.get(
    "DOI:10.1038/nature12373",
    fields=["title", "year", "citationCount"],
)
print(paper.title, paper.year, paper.citationCount)
```

```text
Nanometer scale thermometry in a living cell 2013 1847
```

## Get one paper by any id form

`get()` accepts every documented id form: a bare S2 id (`649def34f8be52c8b66281af98ae884c09aef38b`), `DOI:10.1038/nature12373`, `ARXIV:1304.1068`, `PMID:23903748`, `PMCID:`, `MAG:`, `ACL:`, `PubMedCentral:`, `CorpusId:`, and `URL:`. A DOI resolver URL such as `https://doi.org/10.1038/nature12373` normalizes to the `DOI:` form in `get`, `batch`, `citations`, `references`, and `authors`; a bare DOI stays bare, and the API accepts it. The client percent-encodes every id as one path segment, so pass the raw value and not a pre-encoded one. An unknown id raises `NotFoundError`, and `exists()` returns `False` for one instead.

Without `fields` the API answers with `paperId` only. `fields` is the `select` argument; the key-gated names (`embedding`, `openAccessDoi`) answer HTTP 400 keyless:

```python
paper = await client.papers.get(
    "DOI:10.1038/nature12373",
    select=["title", "year", "citationCount", "externalIds", "tldr"],
)
print(paper.externalIds.DOI, "|", paper.tldr.text[:60])
```

```text
10.1038/nature12373 | A new approach to nanoscale thermometry is demonstrated that
```

The `Paper` model keeps the API's camelCase names (`paperId`, `citationCount`, `openAccessPdf`) and holds fields the API adds later in `model_extra`. [Results](../guide/results.md) covers the models.

## Search papers

`search()` returns one `Page`. `page` and `page_size` map to the API's `offset` and `limit`:

```python
page = await client.papers.search(
    query="photosynthesis",
    fields=["title", "year", "citationCount"],
    page_size=5,
)
print(page.total)
for paper in page.results[:2]:
    print(paper.year, paper.citationCount, paper.title[:60])
```

```text
153278
2016 6368 Graphitic Carbon Nitride (g-C3N4)-Based Photocatalysts for A
1989 7089 Carbon Isotope Discrimination and Photosynthesis
```

`iterate()`, `collect()`, `first()`, and `count()` come from the resource base and take the same arguments. One relevance query reaches at most 10,000 records (`offset + page_size` must stay below 10,000); the client refuses a page whose window crosses the cap with `ConfigurationError` instead of letting the API answer HTTP 400. [Paging](../guide/paging.md) covers the mechanics.

Filters are their own query parameters. Pass them as the typed model or a plain mapping:

```python
from bibliofabric.semanticscholar import PaperSearchFilters

page = await client.papers.search(
    PaperSearchFilters(year="2020-2023", minCitationCount=50),
    query="crispr",
    fields=["title", "year"],
    page_size=5,
)
print(page.total, page.results[0].year)
```

```text
3629 2020
```

The mapping form sends the same request: `client.papers.search({"venue": "Nature"}, query="crispr")`. `openAccessPdf=""` restricts the results to papers with a public PDF.

## Bulk search

`bulk_search()` returns up to 1000 records per call on the `/paper/search/bulk` route, ordered by corpus id rather than relevance. The route has no `limit` parameter; the answer carries a continuation `token`, and `page.next_cursor` holds it:

```python
page = await client.papers.bulk_search("crispr", fields=["title", "year"])
print(page.total, len(page.results))

papers = [paper async for paper in client.papers.bulk_iterate("crispr", limit=200)]
print(len(papers))
```

```text
102734 1000
200
```

`bulk_iterate()` follows the tokens for you and stops at `limit`; `limit=0` yields nothing without a request, and a negative limit raises `ConfigurationError`. It raises `APIError` instead of looping if the API answers the same token twice.

## Fetch many papers at once

`batch()` sends `POST /paper/batch` calls of up to 500 ids each. The API answers `null` for unknown ids, and the client drops those entries, so the result can be shorter than the id list. The POST is a read and is sent with retries:

```python
papers = await client.papers.batch(
    ["DOI:10.1038/nature12373", "ARXIV:2106.15928", "DOI:10.9999/nope"],
    fields=["title", "year"],
)
print(len(papers), [p.year for p in papers])
```

```text
2 [2013, 2021]
```

Blank ids raise `ConfigurationError` before any request.

## Walk the citation graph

`citations()` returns one page of the papers citing a paper, `references()` one page of the papers it cites, and `authors()` one page of its authors. Each citation record carries `citingPaper`, `contexts`, `intents`, `contextsWithIntent`, and `isInfluential`:

```python
citing = await client.papers.citations(
    "DOI:10.1038/nature12373",
    fields=["title", "isInfluential"],
    limit=5,
)
print(len(citing.results), citing.results[0].citingPaper.title[:40])

references = await client.papers.references(
    "DOI:10.1038/nature12373", fields=["title"], limit=5
)
print(len(references.results))

authors = await client.papers.authors("DOI:10.1038/nature12373", limit=5)
print(len(authors.results), authors.results[0].name)
```

```text
5 Luminescence thermometry at the microsca
5
5 G. Kucsko
```

`page.next_cursor` is the next offset or `None` on the last page. The routes serve at most the most recent 10,000 citation and reference edges per paper.

## Complete a partial title

`autocomplete()` returns completion candidates for a partial query, and `search_match()` returns the single paper whose title matches best, with `matchScore` on the result:

```python
candidates = await client.papers.autocomplete("semanti")
print(len(candidates), candidates[0].title)

match = await client.papers.search_match(
    "Nanometer scale thermometry in a living cell",
    fields=["title", "year"],
)
print(match.paper.title, match.matchScore)
```

```text
10 Semantic Image Segmentation with Deep Convolutional Nets and Fully Connected CRFs
Nanometer scale thermometry in a living cell 181.30511
```

`search_match()` raises `NotFoundError` when no candidate passes the relevance threshold.

## Where to go next

- [Authors](authors.md) for the author routes.
- [Errors and rate limits](../guide/errors.md) for the 429s of the anonymous pool.
- [Upstream quirks](upstream-quirks.md) for the id forms the server really accepts.
