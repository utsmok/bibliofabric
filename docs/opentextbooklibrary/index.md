---
title: "Open Textbook Library"
---

# Open Textbook Library

The Open Textbook Library client (`bibliofabric.opentextbooklibrary`) reads
the [Open Textbook Library API](https://open.umn.edu/opentextbooks/api-docs)
of the University of Minnesota and the Open Education Network: the catalog
of openly licensed textbooks with instructor reviews, subjects, publishers,
formats, and per-title MARC records. The API documents itself as OpenAPI
3.0 (version 1.1), needs no key, and answers JSON with no credentials. It
also serves CSV, RSS, and Atom representations that this client does not
read; see [upstream quirks](upstream-quirks.md). Calls return typed Pydantic
models through an async client and a generated sync twin.

## Credentials

The API needs no credentials. The client paces itself to 2 requests per
second with 4 concurrent requests, because the API publishes no rate limit
and shares a host with the reading site. Tune both with
`OPENTEXTBOOKLIBRARY_MAX_REQUESTS_PER_SECOND` and
`OPENTEXTBOOKLIBRARY_MAX_CONCURRENCY`. The constructor also takes a
keyword-only `mailto=` contact address; it overrides `OPENTEXTBOOKLIBRARY_MAILTO`
and appears in the `User-Agent` the client sends.

## Quick start

```python
import asyncio

from bibliofabric.opentextbooklibrary import (
    OpenTextbookLibraryClient,
    TextbookFilters,
)


async def main() -> None:
    async with OpenTextbookLibraryClient() as client:
        page = await client.textbooks.search(
            TextbookFilters(licenses="Attribution", formats="PDF"),
            query="chemistry",
            sort="rating",
        )
        print(page.total, "matches")
        for textbook in page.results[:3]:
            print(" ", textbook.id, textbook.title, f"(rating {textbook.rating})")

        textbook = await client.textbooks.get(4)
        print(textbook.title, "-", textbook.publishers[0].name)
        print([review.overall_rating for review in textbook.reviews])

        page = await client.textbooks.by_subject(18, sort="copyright_year")
        print("accounting:", page.total)

        subjects = await client.subjects.search()
        print("subjects:", len(subjects.results), "top level")

        print(await client.textbooks.count())

        marc = await client.textbooks.marc(4)
        print(marc.splitlines()[0])


asyncio.run(main())
```

## Sync quick start

```python
from bibliofabric.opentextbooklibrary import OpenTextbookLibrarySyncClient

with OpenTextbookLibrarySyncClient() as client:
    for textbook in client.textbooks.iterate(TextbookFilters(language="eng"), limit=5):
        print(textbook.id, textbook.title)
```

Use the sync client in scripts, notebooks, or threads; it never starts or
touches an event loop. Both variants take the same parameters and raise the
same errors.

## What the client offers

| Attribute | Returns | Methods |
|---|---|---|
| `client.textbooks` | `Textbook` records | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, `by_subject`, `marc` |
| `client.subjects` | `Subject` records | `search`, `iterate`, `collect`, `first` (the route has no paging) |

Pages hold 10 records. The API has no page-size parameter, no cursor, and
no field selection, and passing any of them raises `ConfigurationError`
without a request. Sorting takes one of `publication_date`, `rating`, or
`copyright_year` in `sort=`; the API accepts no direction suffix.
`batch_get` is disabled because the API has no multi-id route. `marc(id)`
returns the MARC 21 record of one textbook as the plain-text rendering the
API serves; there is no MARCXML.

The library assigns no DOI to its records, so a `Textbook` carries its
landing page in `url` and ISBN-10 and ISBN-13 in `isbn10` and `isbn13`.
The export adapter of `bibliofabric.export.as_record` turns a `Textbook`
into a source-neutral record with type `book`: contributors credited as
authors become authors, subject names become keywords, and the remaining
fields map directly.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/opentextbooklibrary](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/opentextbooklibrary):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/opentextbooklibrary/quickstart.py): filtered search, detail, subject route, MARC, and bounded iteration.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/opentextbooklibrary/sync_quickstart.py): the same calls with the sync client.

## Next

- [Upstream quirks](upstream-quirks.md): ignored filters, field names that
  differ from the spec, and other live behavior.
- [API reference](reference.md): every public class generated from the source.
