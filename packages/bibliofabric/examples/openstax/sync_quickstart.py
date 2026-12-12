"""The same calls through the sync client, for scripts and notebooks.

Run: uv run python packages/bibliofabric/examples/openstax/sync_quickstart.py
"""

from bibliofabric.openstax import OpenStaxSyncClient


def main() -> None:
    with OpenStaxSyncClient() as client:
        page = client.books.search(query="physics", select=["title"])
        print(page.total, "physics books")
        for book in page.results[:2]:
            print(" ", book.title)

        book = client.books.get(873)
        print(book.title, book.publish_date)


if __name__ == "__main__":
    main()
