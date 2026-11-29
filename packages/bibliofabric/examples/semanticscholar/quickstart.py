"""Fetch a paper, search, and iterate over a bounded list of results.

The client reads ``SEMANTICSCHOLAR_API_KEY`` from the environment (or the
root ``.env``) on its own. The API also serves requests without a key, from
a shared pool that may answer 429 when it is busy.

Run: uv run python packages/bibliofabric/examples/semanticscholar/quickstart.py
"""

import asyncio

from bibliofabric.semanticscholar import SemanticScholarClient


async def run(client: SemanticScholarClient) -> None:
    paper = await client.papers.get(
        "10.1038/nature12373", select=["title", "year", "externalIds"]
    )
    print(paper.title, f"({paper.year})", "doi:", paper.doi)

    page = await client.papers.search(
        query="protein folding",
        select=["title", "year", "citationCount"],
        page_size=5,
    )
    print(f"search total: {page.total}")
    for paper in page.results:
        print(" ", paper.year, paper.citation_count, paper.title)

    async for paper in client.papers.iterate(query="CRISPR", page_size=5, limit=10):
        print("iterated", paper.year, paper.title)


async def main() -> None:
    async with SemanticScholarClient() as client:
        await run(client)


if __name__ == "__main__":
    asyncio.run(main())
