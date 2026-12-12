"""The same calls through the sync client, for scripts and notebooks.

Run: uv run python packages/bibliofabric/examples/opentextbooklibrary/sync_quickstart.py
"""

from bibliofabric.opentextbooklibrary import OpenTextbookLibrarySyncClient


def main() -> None:
    with OpenTextbookLibrarySyncClient() as client:
        page = client.textbooks.search(query="linear algebra", sort="rating")
        print(page.total, "matches")
        for textbook in page.results[:2]:
            print(" ", textbook.id, textbook.title)

        textbook = client.textbooks.get(4)
        print("first format:", textbook.formats[0].type, textbook.formats[0].url)

        subjects = client.subjects.search()
        for subject in subjects.results:
            print(" ", subject.id, subject.name, f"({subject.textbooks_count})")

        marc = client.textbooks.marc(4)
        print("marc first line:", marc.splitlines()[0])


if __name__ == "__main__":
    main()
