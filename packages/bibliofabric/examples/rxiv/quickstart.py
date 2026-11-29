"""Get one preprint by DOI, scan a date window, and iterate a bounded harvest.

Run: uv run python packages/bibliofabric/examples/rxiv/quickstart.py

No credentials are needed. details.by_doi() returns every version of the
preprint, oldest first; details.search() pages through a date window.
"""

import asyncio

from bibliofabric.rxiv import RxivClient


async def main() -> None:
    async with RxivClient() as client:
        versions = await client.details.by_doi("https://doi.org/10.1101/339747")
        for version in versions:
            print(f"version {version.version_number}", version.date, version.doi)

        page = await client.details.search(
            "2026-06-01", "2026-06-02", server="medrxiv", category="epidemiology"
        )
        print(f"{page.total} medRxiv posts over the window")
        for preprint in page.results[:3]:
            print(preprint.doi, (preprint.title or "")[:60])

        collected = await client.details.collect("2026-06-01", "2026-06-01", limit=5)
        for preprint in collected:
            print("collected", preprint.doi, preprint.category)


if __name__ == "__main__":
    asyncio.run(main())
