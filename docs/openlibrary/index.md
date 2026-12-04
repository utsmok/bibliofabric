---
title: "Open Library"
---

# Open Library

The Open Library client (`bibliofabric.openlibrary`) reads the
[Open Library read API](https://openlibrary.org/developers/api): work,
edition, and author records, the search index over works, authors, and
subjects, ISBN lookups, subject pages, and the covers service. Calls return
typed Pydantic models through an async client and a generated sync twin.

## Credentials

The API needs no credentials. The documented pace is 1 request per second
for requests without a descriptive `User-Agent` and 3 per second for
identified requests, so the client paces itself to 1 request per second with
1 concurrent request and sends a `User-Agent` that names the application.
Pass a contact address with the keyword-only `mailto=` argument (or
`OPENLIBRARY_MAILTO`) so Open Library can reach you, and raise the pace with
`OPENLIBRARY_MAX_REQUESTS_PER_SECOND` once your use is identified; see the
[settings guide](../guide/settings.md). Requests to the covers service run
in their own pace class because `covers.openlibrary.org` is a separate host
with its own limits.

## Quick start

```python
import asyncio

from bibliofabric.openlibrary import OpenLibraryClient, WorkFilters


async def main() -> None:
    async with OpenLibraryClient(mailto="you@example.org") as client:
        work = await client.works.get("OL45804W")
        print(work.title, work.key, len(work.covers), "cover ids")

        page = await client.works.search(
            WorkFilters(title="hobbit", author="tolkien"), page_size=2
        )
        print(page.total, "works match")
        for work in page.results:
            print(" ", work.key, work.title, work.first_publish_year)


asyncio.run(main())
```

```text
Fantastic Mr Fox /works/OL45804W 36 cover ids
41 works match
  /works/OL27482W The Hobbit 1937
  /works/OL219602W The Hobbit 1990
```

Observed output of the same calls against the live API during the client's
build; the example script in
`packages/bibliofabric/examples/openlibrary/` prints these lines and more
(author search, an ISBN lookup, a subject page, and a cover URL).

## Sync quick start

```python
from bibliofabric.openlibrary import OpenLibrarySyncClient, WorkFilters

with OpenLibrarySyncClient(mailto="you@example.org") as client:
    book = client.books.get("0-261-10221-4")
    print(book.key, book.title, book.publishers, book.publish_date)

    subject = client.subjects.get("love")
    print(subject.name, subject.work_count, "works indexed")
    print(client.covers.by_isbn("9780451524935"))
```

```text
/books/OL37509862M The Hobbit ['HarperCollins'] 2009
love 19009 works indexed
https://covers.openlibrary.org/b/isbn/9780451524935-M.jpg?default=false
```

Use the sync client in scripts, notebooks, or threads; it never starts or
touches an event loop. See
[async and sync clients](../guide/async-sync.md) for when each fits.
Both variants take the same parameters and raise the same errors.

## What the client offers

| Attribute | Returns | Methods | `get()` accepts |
|---|---|---|---|
| `client.works` | `Work` records and search documents | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, plus `editions(work_id)` | OLID, `/works/<olid>`, or the full URL |
| `client.editions` | `Edition` records | `get`, `exists` | OLID, `/books/<olid>`, or the full URL |
| `client.authors` | `Author` records and search documents | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, plus `works(author_id)` | OLID, `/authors/<olid>`, or the full URL |
| `client.books` | `Edition` records | `get`, `exists` | ISBN-10 or ISBN-13 in any hyphenation |
| `client.subjects` | `Subject` pages and search documents | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count` | subject name or slug (`Love`, `science fiction`) |
| `client.covers` | URLs and downloaded images | `by_isbn`, `by_cover_id`, `by_edition_olid`, `by_author_id`, `cover_url`, `download` | none (URL builders) |

Search pages carry the record total in `Page.total` (`numFound`), and the
`entries` list routes report their total the same way (`size`).
`client.works.editions(work_id)` and `client.authors.works(author_id)` take
`page=` and `page_size=` and return a `Page` like a search. The client
follows redirects, so an ISBN lookup returns the edition record the ISBN
route points to.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/openlibrary](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/openlibrary):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openlibrary/quickstart.py): record lookup, filtered search, author works, ISBN lookup, subject page, covers URL.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openlibrary/sync_quickstart.py): the same calls without asyncio.

## Next

- [Search and records](usage.md): the search index, filters, and the record routes in detail.
- [Covers](covers.md): URL builders and downloads.
- [Upstream quirks](upstream-quirks.md): rate limits, redirect behavior, and other live behavior.
- [API reference](reference.md): every public class generated from the source.
