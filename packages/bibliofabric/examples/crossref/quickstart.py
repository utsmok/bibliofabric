"""Core bibliofabric.crossref usage: get, search, and cursor iteration.

The client reads ``CROSSREF_MAILTO`` from the environment (or the root
``.env``) on its own; without it the example still runs, in the public pool.

Run: uv run python packages/bibliofabric/examples/crossref/quickstart.py
"""

import asyncio

from bibliofabric.crossref import CrossrefClient, WorksFilters


async def main() -> None:
    async with CrossrefClient() as client:
        work = await client.works.get("10.1038/nature12373")
        print(work.doi, work.primary_title)
        print("pool:", client._last_pool or "unknown")

        page = await client.works.search(
            WorksFilters(type="journal-article", has_abstract=True),
            query="proteomics",
            sort="is-referenced-by-count:desc",
            select=["DOI", "title", "is-referenced-by-count"],
            page_size=5,
        )
        for work in page.results:
            print(work.doi, work.is_referenced_by_count, work.primary_title)

        async for work in client.works.iterate(query="crispr", limit=10):
            print("iterated", work.doi)


if __name__ == "__main__":
    asyncio.run(main())
