"""The same DOAJ workflow without an event loop: DoajSyncClient.

Run: uv run python packages/bibliofabric/examples/doaj/sync_quickstart.py
"""

from bibliofabric.doaj import DoajSyncClient


def main() -> None:
    with DoajSyncClient() as client:
        journal = client.journals.get("1664-3224")
        print(journal.title, "-", journal.publisher_name)

        page = client.articles.search(query="title:influenza", page_size=5)
        print(f"{page.total} articles match title:influenza; first rows:")
        for article in page.results:
            print(" ", article.doi, article.title)

        for journal in client.journals.iterate(query="title:virology", limit=5):
            print("iterated", journal.issns, journal.title)


if __name__ == "__main__":
    main()
