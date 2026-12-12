"""Core bibliofabric.opentextbooklibrary usage: search, get, subjects, MARC.

The Open Textbook Library API needs no credentials.

Run: uv run python packages/bibliofabric/examples/opentextbooklibrary/quickstart.py
"""

import asyncio

from bibliofabric.opentextbooklibrary import OpenTextbookLibraryClient, TextbookFilters


async def main() -> None:
    async with OpenTextbookLibraryClient() as client:
        page = await client.textbooks.search(
            TextbookFilters(licenses="Attribution", formats="PDF"),
            query="chemistry",
            sort="rating",
        )
        print(page.total, "matches")
        for textbook in page.results[:3]:
            print(" ", textbook.id, textbook.title, f"(rating {textbook.rating})")

        textbook = await client.textbooks.get(4)
        print("detail:", textbook.title, "-", textbook.publishers[0].name)
        print("subjects:", [subject.name for subject in textbook.subjects])

        page = await client.textbooks.by_subject(18, sort="copyright_year", page=1)
        print("accounting textbooks:", page.total)

        subjects = await client.subjects.search()
        print("subjects:", len(subjects.results), "top level")

        count = await client.textbooks.count()
        print("catalog size:", count)

        marc = await client.textbooks.marc(4)
        print("marc first line:", marc.splitlines()[0])

        async for textbook in client.textbooks.iterate(limit=3):
            print("iterated", textbook.id, textbook.title)


if __name__ == "__main__":
    asyncio.run(main())
