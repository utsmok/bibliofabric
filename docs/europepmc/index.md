---
title: "Europe PMC"
---

# Europe PMC

`bibliofabric.europepmc` is a Python client for the Europe PMC REST web services, the annotations API, and the grants API. It covers article search, article records with full text and citations, text-mined annotations, grants, author and grant profiles, and the preprint subset. Every call returns typed Pydantic models, and each client ships as an async class plus a generated sync twin.

The APIs need no credentials.

## Quick start

```python
import asyncio

from bibliofabric.europepmc import EuropePmcClient


async def main() -> None:
    async with EuropePmcClient() as client:
        page = await client.articles.search(
            query="DOI:10.1038/nature12373", result_type="core", page_size=1
        )
        article = page.results[0]
        print(article.title, f"({article.pub_year})")
        print("cited by:", article.cited_by_count)

        references = await client.articles.references("MED:23903748", page_size=3)
        print("references:", references.total)
        print(references.results[0].title)


asyncio.run(main())
```

```text
Nanometre-scale thermometry in a living cell. (2013)
cited by: 720
references: 22
Quantum dot nano thermometers reveal heterogeneous local temperature maps in living cells
```

## Sync quick start

`EuropePmcSyncClient` is generated from the async source and offers the same methods without `async` and `await`. The page [Async and sync clients](../guide/async-sync.md) explains when to use which.

```python
from bibliofabric.europepmc import EuropePmcSyncClient

with EuropePmcSyncClient() as client:
    page = client.articles.search(
        query="DOI:10.1038/nature12373", result_type="core", page_size=1
    )
    article = page.results[0]
    print(article.title, f"({article.pub_year})")

    references = client.articles.references("MED:23903748", page_size=3)
    print("references:", references.total)
```

```text
Nanometre-scale thermometry in a living cell. (2013)
references: 22
```

## What the client offers

| Attribute | Resource | Common methods | Client-specific methods |
|---|---|---|---|
| `client.articles` | `/search`, `/article/{source}/{id}`, and the per-article routes | `search`, `iterate`, `collect`, `first`, `count`, `get`, `exists`; `batch_get` raises `ConfigurationError` | `search_post`, `iterate_post`, `index_terms`, `full_text_xml`, `book_xml`, `supplementary_files`, `references`, `citations`, `database_links`, `data_links`, `labs_links`, `status_updates`, `evaluations` |
| `client.annotations` | Annotations API | none of the common methods | `by_article_ids`, `by_entity`, `by_provider`, `by_relationship`, `by_section` |
| `client.grants` | Grants (Grist) API | `iterate`, `count`, `first`, `collect` | `search`, with `Page[GrantRecord]` results |
| `client.profiles` | `/profile` and `/fields` | none of the common methods | `profile`, `fields` |
| `client.preprints` | `/search` scoped to `SRC:PPR` | `search`, `iterate`, `collect`, `first`, `count`, `get`, `exists`; `batch_get` raises `ConfigurationError` | `search_post`, `iterate_post`, `supplementary_files`; the inherited `references`, `citations`, and `full_text_xml` raise `ConfigurationError` unconditionally |

Search results are `Article` records; `result_type` picks the record shape (`idlist`, `lite`, `core`). Methods a resource does not support raise `ConfigurationError` before any request. The shared behavior of `search`, `iterate`, `collect`, `first`, and `count` is described in [Paging](../guide/paging.md), and `search(query=...)` query strings in [Search](../guide/search.md).

## Examples

Runnable scripts live in [`packages/bibliofabric/examples/europepmc/`](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/europepmc):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/europepmc/quickstart.py) fetches one article record, searches, and iterates a few hits.
- [`article_citations.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/europepmc/article_citations.py) lists the citations and references of one article.
- [`fulltext_sync.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/europepmc/fulltext_sync.py) fetches JATS full text with the sync client.

## Next

- [Articles](articles.md) covers searching, article records, full text, references, citations, and links.
- [Annotations](annotations.md) covers the text-mined annotations API.
- [Grants, profiles, and preprints](grants-profiles-preprints.md) covers the grants API, the profile endpoint, and the preprint subset.
- [Upstream quirks](upstream-quirks.md) lists where the live API differs from its documentation.
- The [API reference](reference.md) is generated from the source.
