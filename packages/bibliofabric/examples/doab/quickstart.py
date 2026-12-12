"""Search DOAB for open access books and read one by handle.

Run: uv run python packages/bibliofabric/examples/doab/quickstart.py

The REST API gates datacenter addresses; from such a network the search
call answers a 403 error and the OAI example is the usable live check.
"""

import asyncio

from bibliofabric.doab import DoabClient, DoabSyncClient, collection


async def main() -> None:
    async with DoabClient() as client:
        page = await client.works.search(
            query=collection("Knowledge Unlatched (KU)"),
            sort="dc.date.accessioned_dt:desc",
            page_size=5,
        )
        for book in page.results:
            print(book.handle, "|", book.title, "|", book.year, "|", book.doi)

        book = await client.works.by_handle("20.500.12854/62823")
        print("by handle:", book.title, "|", book.publisher)


def sync_version() -> None:
    with DoabSyncClient() as client:
        page = client.works.search(query="open access monographs", page_size=3)
        print("sync search:", [book.title for book in page.results])


if __name__ == "__main__":
    asyncio.run(main())
    sync_version()
