"""Get one paper, search one page, and iterate a bounded harvest.

Run: uv run python packages/bibliofabric/examples/arxiv/quickstart.py

No credentials are needed. arXiv asks for at most one request every three
seconds, so each call takes a moment.
"""

import asyncio

from bibliofabric.arxiv import ArxivClient, clause


async def main() -> None:
    async with ArxivClient() as client:
        paper = await client.query.get("1706.03762")
        print(paper.title)
        print(paper.arxiv_id, f"v{paper.version_number}", paper.pdf_url)

        query = clause("ti", "attention is all you need")
        page = await client.query.search(query=query, page_size=5)
        print(f"{page.total} results for {query!r}")
        for record in page.results:
            print(record.versioned_id, record.author_names[0])

        async for record in client.query.iterate(query="cat:cs.CL", limit=5):
            print("iterated", record.versioned_id, record.primary_category)


if __name__ == "__main__":
    asyncio.run(main())
