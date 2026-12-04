"""Core bibliofabric.openlibrary usage: lookup, search, and covers.

The Open Library read API needs no credentials.

Run: uv run python packages/bibliofabric/examples/openlibrary/quickstart.py
"""

import asyncio

from bibliofabric.openlibrary import OpenLibraryClient, WorkFilters


async def main() -> None:
    async with OpenLibraryClient(mailto="you@example.org") as client:
        # get accepts the bare OLID, the record path, or the full URL.
        work = await client.works.get("/works/OL45804W")
        print(work.title, work.key, len(work.covers), "cover ids")

        page = await client.works.search(
            WorkFilters(title="hobbit", author="tolkien"), page_size=2
        )
        print(page.total, "works match")
        for work in page.results:
            print(" ", work.key, work.title, work.first_publish_year)

        author = await client.authors.search(query="ursula le guin", page_size=1)
        first = author.results[0]
        print("author:", first.key, first.name, "| top work:", first.top_work)

        book = await client.books.get("0-261-10221-4")
        print("isbn lookup:", book.key, book.title, book.publishers, book.publish_date)

        subject = await client.subjects.get("love")
        print("subject:", subject.name, subject.work_count, "works indexed")
        print("cover url:", client.covers.by_isbn("9780451524935"))


if __name__ == "__main__":
    asyncio.run(main())
