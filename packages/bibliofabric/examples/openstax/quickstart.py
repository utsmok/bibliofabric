"""Core bibliofabric.openstax usage: search, filters, get, by_slug, export.

The OpenStax CMS API needs no credentials.

Run: uv run python packages/bibliofabric/examples/openstax/quickstart.py
"""

import asyncio

from bibliofabric.export.record import as_record
from bibliofabric.openstax import BookFilters, OpenStaxClient


async def main() -> None:
    async with OpenStaxClient() as client:
        print(await client.books.count(), "books in the catalog")

        page = await client.books.search(
            BookFilters(book_state="live"), select=["title"], page_size=5
        )
        for book in page.results:
            print(" ", book.slug_value, "-", book.title)

        book = await client.books.get(873)
        print("detail:", book.title, "-", book.license_name, book.license_version)
        print("  authors:", ", ".join(book.author_names[:3]))
        print("  digital ISBN:", book.digital_isbn_13)

        by_slug = await client.books.by_slug("chemistry-2e")
        if by_slug is not None:
            print("by_slug:", by_slug.id, by_slug.title)

        spanish = await client.books.collect(filters=BookFilters(locale="es"))
        print("spanish editions:", len(spanish))

        record = as_record(book)
        print("export:", record.type, record.isbns, record.keywords)


if __name__ == "__main__":
    asyncio.run(main())
