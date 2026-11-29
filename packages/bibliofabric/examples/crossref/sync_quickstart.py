"""The sync Crossref client: the same calls without asyncio.

Run: uv run python packages/bibliofabric/examples/crossref/sync_quickstart.py
"""

from bibliofabric.crossref import CrossrefSyncClient


def main() -> None:
    with CrossrefSyncClient() as client:
        work = client.works.get("10.1038/nature12373")
        print(work.primary_title, f"({work.issued.year if work.issued else '?'})")

        total = client.works.count(
            {"type": "journal-article", "from-pub-date": "2024-01-01"}
        )
        print(f"journal articles published since 2024: {total}")

        page = client.works.search(
            query="photosynthesis", page_size=5, select=["DOI", "title"]
        )
        for result in page.results:
            print(result.doi, result.primary_title)

        # Offset paging keeps this inside the 10,000-entry window.
        for journal in client.journals.search(query="physics", page_size=5).results:
            print(journal.primary_title)


if __name__ == "__main__":
    main()
