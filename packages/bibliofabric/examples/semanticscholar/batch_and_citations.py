"""Batch paper lookup and the citation graph around one seed paper.

Batch requests take the same id forms as ``get``; unknown ids come back as
``null`` and are dropped. ``citations`` and ``references`` page through the
papers that cite, and are cited by, the seed.

Run: uv run python packages/bibliofabric/examples/semanticscholar/batch_and_citations.py
"""

import asyncio

from bibliofabric.semanticscholar import SemanticScholarClient


async def run(client: SemanticScholarClient) -> None:
    papers = await client.papers.batch_get(
        [
            "10.1038/nature12373",  # bare DOI
            "https://doi.org/10.18637/jss.v046.i03",  # resolver URL
            "ARXIV:2106.15928",
            "DOI:10.9999/not-a-real-doi",  # unknown; dropped
        ],
        select=["title", "year", "citationCount"],
    )
    print(f"batch found {len(papers)} papers:")
    for paper in papers.values():
        print(" ", paper.year, paper.title)

    seed = await client.papers.get("ARXIV:1706.03762", select=["title", "year"])
    assert seed.paper_id is not None
    print("seed:", seed.title)

    citing = await client.papers.citations(
        seed.paper_id, select=["title", "isInfluential"], page_size=5
    )
    print(f"citing papers fetched: {len(citing.results)}")
    for citation in citing.results:
        paper = citation.citing_paper
        if paper is not None:
            print("  cited by", paper.title)

    references = await client.papers.references(
        seed.paper_id, select=["title"], page_size=5
    )
    for reference in references.results:
        paper = reference.cited_paper
        if paper is not None:
            print("  cites", paper.title)


async def main() -> None:
    async with SemanticScholarClient() as client:
        await run(client)


if __name__ == "__main__":
    asyncio.run(main())
