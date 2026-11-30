"""Search the CORE works corpus and walk a result set.

Run: uv run python packages/bibliofabric/examples/core/quickstart.py

Credentials come from the CORE_API_KEY environment variable (or a .env
file); the API also answers keyless requests at a small quota.
"""

import asyncio

from bibliofabric.core import CoreClient


async def main() -> None:
    async with CoreClient() as client:
        page = await client.works.search(
            query='yearPublished>2020 AND title:"machine learning"',
            page_size=10,
        )
        print(page.total, "matches")
        for work in page.results[:5]:
            print(work.id, work.title, work.year_published)

        if page.results:
            work = page.results[0]
            record = await client.works.get(str(work.id))
            print("doi:", record.doi, "download:", record.download_url)
            stats = await client.works.stats(str(work.id))
            print("deposited:", stats.deposited_date)

        count = await client.works.count(query='title:"quantum dots"')
        print("quantum dots:", count, "works")


asyncio.run(main())
