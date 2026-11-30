"""Read the HAL referentials: structures, journals, domains, document types.

Run: uv run python packages/bibliofabric/examples/hal/referentials.py
"""

import asyncio

from bibliofabric.hal import HalClient


async def main() -> None:
    async with HalClient() as client:
        # One referential record by its docid.
        structure = await client.structures.get("121353")
        print(structure.name, f"({structure.type}, {structure.country})")

        # Search a referential like the document index.
        journals = await client.journals.search(
            query="text:quantum electronics", page_size=3
        )
        print(f"journals: {journals.total}")
        for journal in journals.results:
            print(journal.title, journal.issn)

        # The document type table answers in one request, subtypes included.
        for doctype in await client.document_types.list_types():
            children = ", ".join(child.code for child in doctype.children)
            suffix = f" ({children})" if children else ""
            print(doctype.code, doctype.label, suffix)

        # Portal instances let you scope a search to one portal.
        page = await client.in_portal("tel").search(
            query="*:*", page_size=3, select=["docid", "halId_s", "title_s"]
        )
        print(f"theses: {page.total}")
        for record in page.results:
            print(record.hal_id, record.main_title[:60])


if __name__ == "__main__":
    asyncio.run(main())
