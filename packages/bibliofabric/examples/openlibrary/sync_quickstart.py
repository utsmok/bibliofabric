"""The generated sync twin of quickstart.py: the same calls without asyncio.

``OpenLibrarySyncClient`` is generated from the async client and exposes the
same methods. The Open Library read API needs no credentials.

Run: uv run python packages/bibliofabric/examples/openlibrary/sync_quickstart.py
"""

from bibliofabric.openlibrary import OpenLibrarySyncClient, WorkFilters


def main() -> None:
    with OpenLibrarySyncClient(mailto="you@example.org") as client:
        work = client.works.get("/works/OL45804W")
        print(work.title, work.key, len(work.covers), "cover ids")

        page = client.works.search(
            WorkFilters(title="hobbit", author="tolkien"), page_size=2
        )
        print(page.total, "works match")
        for work in page.results:
            print(" ", work.key, work.title, work.first_publish_year)

        first = client.authors.search(query="ursula le guin", page_size=1).results[0]
        print("author:", first.key, first.name, "| top work:", first.top_work)

        book = client.books.get("0-261-10221-4")
        print("isbn lookup:", book.key, book.title, book.publishers, book.publish_date)

        subject = client.subjects.get("love")
        print("subject:", subject.name, subject.work_count, "works indexed")
        print("cover url:", client.covers.by_isbn("9780451524935"))


if __name__ == "__main__":
    main()
