"""Fetch a journal by ISSN, an article by DOI, and iterate a small search.

Run: uv run python packages/bibliofabric/examples/doaj/quickstart.py
"""

import asyncio

from bibliofabric.doaj import DoajClient


async def main() -> None:
    async with DoajClient() as client:
        # get() accepts the grouped and the compact ISSN spelling and URLs.
        journal = await client.journals.get("1932-6203")
        print(journal.title, "-", journal.publisher_name)
        print("ISSNs:", journal.issns)

        article = await client.articles.get("10.3389/fpubh.2020.00115")
        print(article.title, f"({article.bibjson.year})")

        page = await client.journals.search(query="title:climate", page_size=5)
        print(f"{page.total} journals match title:climate; first rows:")
        for row in page.results:
            print(" ", row.issns, row.title)

        async for journal in client.journals.iterate(query="title:phenology", limit=10):
            print("iterated", journal.issns, journal.title)


if __name__ == "__main__":
    asyncio.run(main())
