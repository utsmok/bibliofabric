---
title: "OpenStax"
---

# OpenStax

The OpenStax client (`bibliofabric.openstax`) reads the public CMS API of
OpenStax at `https://openstax.org/apps/cms/api/v2`, a Wagtail pages API. It
wraps the book catalog of about 130 textbooks: the listing with
limit and offset paging, free-text search, sorting, and field selection,
single pages by numeric CMS id, and lookup by slug. Calls return typed
Pydantic models through an async client and a generated sync twin.

## Credentials

The API needs no credentials. OpenStax publishes no documented rate limit,
so the client paces itself to 2 requests per second with 2 concurrent
requests; both are settings (`OPENSTAX_MAX_REQUESTS_PER_SECOND`,
`OPENSTAX_MAX_CONCURRENCY`). Pass a contact address with the keyword-only
`mailto=` argument so OpenStax can reach you before limiting; see the
[settings guide](../guide/settings.md).

## Quick start

```python
import asyncio

from bibliofabric.openstax import BookFilters, OpenStaxClient


async def main() -> None:
    async with OpenStaxClient(mailto="you@example.org") as client:
        print(await client.books.count(), "books in the catalog")

        page = await client.books.search(BookFilters(book_state="live"))
        print(page.total, "live books")
        for book in page.results[:3]:
            print(" ", book.slug_value, book.title)

        book = await client.books.get(873)
        print(book.title, book.digital_isbn_13)

        chemistry = await client.books.by_slug("chemistry-2e")
        print(chemistry.id if chemistry else "not found")


asyncio.run(main())
```

```text
130 books in the catalog
84 live books
  additive-manufacturing-essentials Additive Manufacturing Essentials
  algebra-1 Algebra 1
  algebra-and-trigonometry-2e Algebra and Trigonometry 2e
Additive Manufacturing Essentials 978-1-961584-65-5
298
```

Observed output of the same calls against the live API during the client's
build; the example script in
`packages/bibliofabric/examples/openstax/` prints these lines and more.

## What the books carry

Each `Book` model holds the page metadata (`meta.slug`, `meta.html_url`,
`meta.locale`), the publication state (`book_state`: `live`,
`coming_soon`, `retired`, `unlisted`, or `deprecated`), the publication
date, the content identifiers (`cnx_id`, `book_uuid`), the reading links
(`webview_link`, `pdf_url`, `high_resolution_pdf_url`), up to four ISBN-13
fields (digital, hardcover print, softcover print, assignable), the
license (`license_name`, `license_version`, `license_url`), the named
authors with affiliations, the subjects and categories the book belongs
to, its instructor and student resources, and its translations.

## Exports

The `export` module registers an `as_record` adapter, so OpenStax books
flow into the shared export writers as type `book` with the ISBN-13s
normalized, the license name, the locale as language, and the slug as the
source id:

```python
from bibliofabric.export.record import as_record

record = as_record(book)
```

## What the client does not cover

Subjects are not a page type of the CMS API; they ride on each book record
in `book_subjects`, `k12book_subjects`, and `book_categories`, so the
client exposes them as model fields and not as a `subjects` resource. The
exercises API at `exercises.openstax.org` needs OAuth and is out of scope.
See [upstream quirks](upstream-quirks.md) for the request-level details.
