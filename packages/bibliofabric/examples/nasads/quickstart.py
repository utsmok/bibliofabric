"""Search records, walk a cursor, and export a bibliography.

Run: uv run python packages/bibliofabric/examples/nasads/quickstart.py

Reads the token from NASADS_API_TOKEN (a .env file works). Get one at
https://ui.adsabs.harvard.edu/user/settings/token.
"""

import asyncio

from bibliofabric.nasads import NasAdsClient, RecordFilters


async def main() -> None:
    async with NasAdsClient() as client:
        record = await client.records.get("2018Sci...359.1453C")
        print(record.title[0], f"({record.year})")

        total = await client.records.count(
            RecordFilters(database="astronomy", property="refereed"),
            query="exoplanet atmospheres",
        )
        print(f"refereed astronomy papers on exoplanet atmospheres: {total}")

        page = await client.records.search(
            query='title:"transiting exoplanets"',
            select=["bibcode", "title", "citation_count"],
            sort="citation_count:desc",
            page_size=5,
        )
        for result in page.results:
            print(result.bibcode, result.citation_count, result.title[0])

        # Bounded cursor iteration: 10 records stay near the start of the
        # result list.
        async for record in client.records.iterate(
            query="black holes", sort="bibcode asc", limit=10
        ):
            print(record.bibcode)


if __name__ == "__main__":
    asyncio.run(main())
