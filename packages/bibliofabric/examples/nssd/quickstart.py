"""Core bibliofabric.nssd usage: search and iterate NSSD literature.

NSSD needs no credentials. Reuse of its content must attribute
国家哲学社会科学文献中心, and systematic or bulk downloading is forbidden.

Run: uv run python packages/bibliofabric/examples/nssd/quickstart.py
"""

import asyncio

from bibliofabric.nssd import NssdClient


async def main() -> None:
    async with NssdClient() as client:
        page = await client.works.search(query="乡村振兴 AND 数字治理", page_size=5)
        print(page.total, "records; first page:")
        for record in page.results:
            print(" ", record.years, record.title, f"[{record.journal}]")

        count = await client.works.count(query='(IKTE="乡村治理" OR IKST="乡村治理")')
        print("乡村治理 matches:", count)

        fetched = 0
        async for _record in client.works.iterate(
            query="数字治理 乡村", page_size=20, limit=40
        ):
            fetched += 1
        print("iterated", fetched, "records")

        # One real record, mapped for export.
        first = page.results[0]
        print("landing page:", first.url)
        print("authors:", "、".join(first.authors))


if __name__ == "__main__":
    asyncio.run(main())
