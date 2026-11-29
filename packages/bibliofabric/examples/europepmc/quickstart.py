"""Search Europe PMC, fetch one article record, and iterate a few hits.

Run: uv run python packages/bibliofabric/examples/europepmc/quickstart.py
"""

import asyncio

from bibliofabric.europepmc import EuropePmcClient


async def main() -> None:
    async with EuropePmcClient() as client:
        # One article record by combined id (SOURCE:ID). "MED" is PubMed.
        article = await client.articles.get("MED:23903748")
        print(article.title, f"({article.pub_year})")

        # A small search: open access papers that mention CRISPR.
        # result_type="lite" keeps the page small; "core" adds abstracts,
        # MeSH headings, and grants.
        page = await client.articles.search(
            query="CRISPR AND OPEN_ACCESS:Y",
            result_type="lite",
            page_size=5,
        )
        print(f"total hits: {page.total}")
        for record in page.results:
            print(record.pmid, record.pmcid, record.title)

        # Cursor iteration over a query, stopped after 10 records.
        count = 0
        async for record in client.articles.iterate(
            query="nanodiamond AND SRC:MED",
            result_type="lite",
            page_size=5,
            limit=10,
        ):
            count += 1
            print("iterated", record.id, record.title)


if __name__ == "__main__":
    asyncio.run(main())
