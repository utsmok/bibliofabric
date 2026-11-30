"""Search, lookup, and the service point directory of the RAiD Federation API.

Run: uv run python packages/bibliofabric/examples/raid/quickstart.py
"""

import asyncio

from bibliofabric.raid import RaidClient


async def main() -> None:
    async with RaidClient() as client:
        # Keyword search over every title and description; results carry the
        # complete metadata record.
        page = await client.raids.search(query="coral reef", page_size=5)
        print(f"{page.total} RAiDs mention 'coral reef'; first page:")
        for raid in page.results:
            titles = [title.text for title in raid.title]
            print(" ", raid.id, "-", titles[0] if titles else "(untitled)")

        # Identifier filters accept bare ids and URLs; at most one per request.
        page = await client.raids.search(
            {"ror": "https://ror.org/038sjwq14"}, page_size=5
        )
        print(f"\n{page.total} RAiDs owned by ROR 038sjwq14")

        # A single RAiD by handle path or full URL.
        raid = await client.raids.get("https://raid.org/10.26259/488751")
        span = f"{raid.date.start_date} to {raid.date.end_date}" if raid.date else "?"
        print("\nlookup:", raid.id, "|", span)

        # Every RAiD minted under one service point's handle prefix.
        under = await client.raids.by_prefix("10.26312")
        print(f"\n{len(under)} RAiDs under prefix 10.26312")

        # The directory of the federated registration agencies.
        points = await client.service_points.list()
        print(f"\n{len(points)} service points; first three:")
        for point in points[:3]:
            print(" ", point.id, point.name, point.identifier_owner)


if __name__ == "__main__":
    asyncio.run(main())
