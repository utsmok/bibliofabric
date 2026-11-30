"""Search BASE, fetch one record, count a query, and iterate a few hits.

Run: uv run python packages/bibliofabric/examples/base/quickstart.py

The interface needs a whitelisted IP or an apikey; put the key in a .env
file as BASE_API_KEY=... and the client picks it up. The interface paces
requests at one per second.
"""

import asyncio

from bibliofabric.base import BaseClient


async def main() -> None:
    async with BaseClient() as client:
        # One page of a fielded SOLR query, five records per answer.
        page = await client.documents.search(
            query='dctitle:"quantum dot" AND dcyear:[2020 TO 2024]',
            page_size=5,
        )
        print("total hits:", page.total)
        for record in page.results:
            print(record.id, record.year, record.title)

        # One record by dcdocid (a one-record search under the hood).
        first = page.results[0] if page.results else None
        if first is not None and first.id is not None:
            record = await client.documents.get(first.id)
            print(record.creator, record.link)

        # The total of a query without records: hits=0 is a valid page size.
        total = await client.documents.count(query="dcsubject:education")
        print("education documents:", total)

        # Records one by one, at the documented pace of the client.
        count = 0
        async for record in client.documents.iterate(
            query='dctitle:"quantum dot"', page_size=125, limit=10
        ):
            count += 1
            print("iterated", record.id)


if __name__ == "__main__":
    asyncio.run(main())
