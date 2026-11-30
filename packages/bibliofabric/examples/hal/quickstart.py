"""Search HAL documents, fetch one record, and iterate a few hits.

Run: uv run python packages/bibliofabric/examples/hal/quickstart.py
"""

import asyncio

from bibliofabric.hal import DocumentFilters, HalClient


async def main() -> None:
    async with HalClient() as client:
        # One document record by HAL identifier, DOI, docid, or record URL.
        document = await client.documents.get("hal-03923934")
        print(document.main_title, f"({document.produced_year})")
        print("doi:", document.doi, "main file:", document.file_main)

        # A small search: recent journal articles that carry a DOI.
        page = await client.documents.search(
            query="microbiology",
            filters=DocumentFilters(doc_type="ART", has_doi=True),
            page_size=5,
            select=["docid", "halId_s", "title_s", "doiId_s", "producedDateY_i"],
        )
        print(f"total hits: {page.total}")
        for record in page.results:
            print(record.hal_id, record.main_title[:60])

        # Cursor iteration over a query, stopped after 10 records. The walk
        # sorts on `docid asc` unless you sort otherwise.
        count = 0
        async for record in client.documents.iterate(
            query="domestication", page_size=20, limit=10, select=["docid", "title_s"]
        ):
            count += 1
            print("iterated", record.docid, record.main_title[:50])


if __name__ == "__main__":
    asyncio.run(main())
