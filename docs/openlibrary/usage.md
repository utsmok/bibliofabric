---
title: "Open Library search and records"
---

# Search and records

This page describes the routes behind `bibliofabric.openlibrary`: the search
index over works, authors, and subjects, and the single-record routes for
works, editions, authors, and subjects.

## Work search

`client.works.search()` reads `/search.json`. `query=` is the free-text
query (`q`); `WorkFilters` carries the documented filter parameters, and
`extra="allow"` accepts any other Solr field of the index.

```python
import asyncio

from bibliofabric.openlibrary import OpenLibraryClient, WorkFilters


async def main() -> None:
    async with OpenLibraryClient(mailto="you@example.org") as client:
        page = await client.works.search(
            WorkFilters(
                subject="fantasy",
                publish_year="[2000 TO 2005]",
                has_fulltext=True,
                language="eng",
            ),
            query="dragons",
            page=1,
            page_size=100,
        )
        print(page.total, page.results[0].title)


asyncio.run(main())
```

Filter fields: `title`, `author` (a name, not an id), `author_key`, `subject`,
`place`, `person`, `time`, `publisher`, `language` (MARC code, `eng`),
`publish_year` (one year, a comma list, or a Solr range like
`[2000 TO 2005]`), `isbn`, `ia` (an Internet Archive identifier),
`has_fulltext`, and `public_scan`. A sequence value repeats the parameter
once per value. The search document fields land on the same `Work` model as
the record fields: `author_key`, `author_name`, `first_publish_year`,
`edition_count`, `cover_edition_key`, `ebook_access`, `ia`, and the rest are
all optional members of `Work`.

`iterate`, `collect`, `first`, and `count` walk the same route. Counting
requests one record and reads `numFound`, so a count costs one request.

## Editions of a work

The editions of a work come from `/works/{id}/editions.json`, reachable as
`client.works.editions(work_id)`:

```python
import asyncio

from bibliofabric.openlibrary import OpenLibraryClient


async def main() -> None:
    async with OpenLibraryClient(mailto="you@example.org") as client:
        page = await client.works.editions("OL45804W", page_size=50)
        print(page.total, "editions")


asyncio.run(main())
```

The route reports the edition total as `Page.total` (`size`). It pages with
`page` and `page_size`, one request per page.

## Author search and the works of an author

`client.authors.search()` reads `/search/authors.json`; the route documents
`q` as its only parameter, and `AuthorFilters` carries it. The search
documents carry `top_work`, `work_count`, `top_subjects`, and the
community rating fields alongside the record fields, all on one `Author`
model.

`client.authors.works(author_id)` reads `/authors/{id}/works.json`:

```python
import asyncio

from bibliofabric.openlibrary import OpenLibraryClient


async def main() -> None:
    async with OpenLibraryClient(mailto="you@example.org") as client:
        page = await client.authors.works("OL31353A", page=1, page_size=50)
        print(page.total, "works")
        print(page.results[0].title)


asyncio.run(main())
```

The route pages with `page` and `page_size`. Passing `offset` upstream
answers an HTML 500 page, so the client never sends it.

## Records by id

| Call | Route | Model |
|---|---|---|
| `client.works.get(id)` | `/works/{olid}.json` | `Work` |
| `client.editions.get(id)` | `/books/{olid}.json` | `Edition` |
| `client.authors.get(id)` | `/authors/{olid}.json` | `Author` |
| `client.books.get(isbn)` | `/isbn/{isbn}.json` | `Edition` |
| `client.subjects.get(name)` | `/subjects/{name}.json` | `Subject` |

Every `get` accepts the bare id, the record path (`/works/OL45804W`), and
the full URL. `client.books.get` accepts an ISBN-10 or ISBN-13 in any
hyphenation and normalizes it to the compact ISBN-13; the route redirects to
the edition record, and the client follows redirects, so the answer is an
`Edition`. Unknown ids raise `NotFoundError`, with one exception:
`/subjects/{name}.json` always answers 200, and an unknown subject carries
an empty `works` list.

`client.subjects.get("love")` returns the subject page with the works under
the subject; the subject index (`client.subjects.search()`) reads
`/search/subjects.json` and returns `Subject` records with `count` and
`work_count` from the index.

```python
import asyncio

from bibliofabric.openlibrary import OpenLibraryClient


async def main() -> None:
    async with OpenLibraryClient(mailto="you@example.org") as client:
        subject = await client.subjects.get("science fiction")
        print(subject.name, subject.work_count, len(subject.works), "works on the page")


asyncio.run(main())
```

## Field selection, sorting, and batch lookup

Open Library's search index has no documented `sort`, field selection
(`fields=`), or multi-record lookup route, so those entry points are not
part of the dialect: passing `sort=` or `select=` raises
`ConfigurationError` without a request, and `batch_get` is disabled on the
record resources. Raw extras travel through `params=` on every method.
