"""Fetch an ISSN record, resolve its cluster, and search the Portal.

Run: uv run python packages/bibliofabric/examples/issn/quickstart.py
"""

import asyncio

from bibliofabric.issn import IssnClient


async def main() -> None:
    async with IssnClient() as client:
        # get() accepts the grouped and the compact spelling and URLs; the
        # check digit is validated before a request leaves the process.
        record = await client.records.get("0028-0836")
        print(record.title, "-", record.medium, "- ISSN-L", record.issn_l)

        # A member ISSN (the online medium of Nature) resolves to the cluster.
        cluster = await client.issn_l.get("1476-4687")
        print(
            "cluster:",
            [(part.identifier, part.format) for part in cluster.has_part],
        )

        total = await client.records.count(query="nature")
        print(f"{total} portal records match 'nature'")

        page = await client.records.search("nature", page_size=20)
        for hit in page.results[:5]:
            print(" ", hit.issn, hit.medium_label, "-", hit.title)

        async for hit in client.records.iterate("open access", limit=10):
            print("iterated", hit.issn, hit.title)


if __name__ == "__main__":
    asyncio.run(main())
