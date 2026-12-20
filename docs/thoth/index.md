---
title: "Thoth"
---

# Thoth

`bibliofabric.thoth` is a Python client for the [Thoth Open Metadata](https://thoth.pub/) GraphQL API (`https://api.thoth.pub/graphql`), the open-metadata service for open-access books run by Thoth / Open Book Publishing. It searches works, books, and publishers, looks records up by DOI or Thoth UUID, and sends raw GraphQL queries. Every call returns typed Pydantic models, and the client ships as an async class plus a generated sync twin.

The API needs no credentials, and the client paces itself at two requests per second.

## Quick start

```python
import asyncio

from bibliofabric.thoth import ThothClient


async def main() -> None:
    async with ThothClient() as client:
        print("books:", await client.books.count())
        print("publishers:", await client.publishers.count())

        hits = await client.books.search(filter="climate", limit=2)
        for book in hits:
            print(book.full_title, f"({book.publication_date})")

        book = await client.works.get_by_doi("10.2307/jj.33676924")
        print(book.full_title, "|", book.work_type, "|", book.license)
        print("publisher:", book.imprint.publisher.publisher_name)
        for contributor in book.contributions[:2]:
            print("contributor:", contributor.contribution_type, contributor.full_name)


asyncio.run(main())
```

```text
books: 7010
publishers: 131
A Climate Agenda for System Change: From Theory to Social Transformation (2013-12-13)
African Futures in the Making (2026-01-27)
African Futures in the Making | EDITED_BOOK | https://creativecommons.org/licenses/by-nc-nd/4.0/
publisher: Boydell & Brewer Ltd
contributor: EDITOR Detlef Müller-Mahn
contributor: EDITOR Michael Bollig
```

The counts and titles above come from the live API on 2026-12-20 and move as Thoth ingests new records.

## Sync quick start

`ThothSyncClient` is generated from the async source and offers the same methods without `async` and `await`. The page [Async and sync clients](../guide/async-sync.md) explains when to use which.

```python
from bibliofabric.thoth import ThothSyncClient

with ThothSyncClient() as client:
    hits = client.books.search(filter="climate", limit=2)
    book = client.works.get_by_doi("10.2307/jj.33676924")
    print(len(hits), book.full_title)
```

## What the client offers

| Attribute | Reads | Methods |
|---|---|---|
| `client.works` | every work in Thoth | `search`, `count`, `get` (by Thoth UUID), `get_by_doi` |
| `client.books` | the books collection | `search`, `count`, `get_by_doi` |
| `client.publishers` | publisher records | `search`, `count`, `get` |
| `client.graphql()` | any query against the raw GraphQL endpoint | one call, returns the `data` object |

`search()` takes `filter=` (free text), `limit=` (default 25), `offset=`, and, on works and books, `license_is_open=`. The client translates the calls into GraphQL queries with typed variables and parses the answer rows into `ThothWork`, `ThothPublisher`, and their nested models. A work carries its imprint with the publisher, its `publications` (one per format manifestation, with ISBN), and its `contributions` (one per contributor credit).

## Records by DOI and UUID

`get_by_doi()` accepts a bare DOI, a `doi:` prefix, or an `https://doi.org/` URL, and sends the canonical `https://doi.org/` form to Thoth:

```python
book = await client.books.get_by_doi("doi:10.2307/jj.33676924")
work = await client.works.get("b5c810e1-c847-4553-a24e-9893164d9786")
publisher = await client.publishers.get("2b703604-29f4-4b54-8004-3727685d69c2")
```

Thoth has no search route for publishers by name beyond the `filter=` text of `publishers.search()`. When a record does not exist, the live API answers a GraphQL error and the client raises `APIError`; see [upstream quirks](upstream-quirks.md).

## Raw GraphQL

`client.graphql(query, variables)` posts any query and returns the `data` object as a plain dict. Use it for Thoth fields the typed resources do not select:

```python
data = await client.graphql(
    "query($limit: Int) { works(limit: $limit) { workId fullTitle } }",
    {"limit": 5},
)
```

A GraphQL answer that carries `errors` raises `APIError` with the error list in the message.

## Next

- [Upstream quirks](upstream-quirks.md) lists where the live API differs from its GraphQL schema.
- The [API reference](reference.md) is generated from the source.
