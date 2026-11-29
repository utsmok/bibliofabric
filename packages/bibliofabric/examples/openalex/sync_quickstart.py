"""The sync client: the same calls without asyncio.

Run: uv run python packages/bibliofabric/examples/openalex/sync_quickstart.py
"""

from bibliofabric.openalex import OpenAlexSyncClient


def main() -> None:
    with OpenAlexSyncClient() as client:
        work = client.works.get("W2741809807")
        print(work.title, f"({work.publication_year})")

        total = client.works.count({"is_oa": True, "publication_year": 2024})
        print(f"OA works from 2024: {total}")

        page = client.works.search(
            {"publication_year": 2024},
            query="photosynthesis",
            select=["id", "title"],
            page_size=5,
        )
        for result in page.results:
            print(result.id, result.title)

        # 10 records stay inside the first cursor page, so this works
        # without an API key.
        count = 0
        for author in client.authors.iterate(query="chemistry", limit=10):
            print(author.id, author.display_name)
            count += 1
        print(f"iterated {count} authors")


if __name__ == "__main__":
    main()
