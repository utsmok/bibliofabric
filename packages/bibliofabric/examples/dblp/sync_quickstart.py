"""The same DBLP calls as quickstart.py, without asyncio.

Run: uv run python packages/bibliofabric/examples/dblp/sync_quickstart.py
"""

from bibliofabric.dblp import DblpSyncClient


def main() -> None:
    with DblpSyncClient() as client:
        page = client.publications.search(query="database", page_size=3)
        print(f"{page.total} publications match 'database'; first:")
        for row in page.results:
            print(" ", row.key, "-", row.title)

        page = client.authors.search(query="gerhard weikum")
        author = page.results[0]
        print("author:", author.name, f"({author.pid})")

        record = client.records.get("journals/biodb/JoshiMKJIS25")
        print(
            "record:",
            record.pubtype,
            record.key,
            f"({len(record.authors)} authors, year {record.year})",
        )


if __name__ == "__main__":
    main()
