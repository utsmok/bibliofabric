"""Fetch a ChemRxiv preprint by id and by DOI, search, and iterate.

Run: uv run python packages/bibliofabric/examples/chemrxiv/quickstart.py

The public chemrxiv.org API endpoint retired on 2026-01-21 when ChemRxiv
moved to Wiley Research Exchange Preprints, so this script runs against the
Cambridge Open Engage demo instance that still serves the same API. Point
BASE_URL at a live Engage host to run it there.
"""

import asyncio

from bibliofabric.chemrxiv import ChemRxivClient

BASE_URL = "https://www.cambridge.org/engage/coe/public-api/v1"


async def main() -> None:
    async with ChemRxivClient(base_url=BASE_URL) as client:
        page = await client.items.search(query="electrocardiogram", page_size=5)
        print(f"{page.total} preprints match; first rows:")
        for item in page.results:
            license_name = item.license.name if item.license else "no license"
            print(" ", item.id, item.title, f"[{license_name}]")

        first = page.results[0]
        assert first.id is not None and first.doi is not None
        again = await client.items.get(first.id)
        print("by id:", again.title)

        if first.doi is None:
            return
        by_doi = await client.items.by_doi(first.doi)
        print("by doi:", by_doi.title)

        categories = await client.categories.search()
        if categories.results:
            print(f"{categories.total} categories; first:", categories.results[0].name)
        else:
            print("this instance publishes no categories")

        async for item in client.items.iterate(query="preprint", limit=5):
            title = item.title or ""
            print("iterated", item.id, title[:60])

        version = await client.api_version()
        print("api version:", version)


if __name__ == "__main__":
    asyncio.run(main())
