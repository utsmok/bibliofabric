"""The sync client: the same calls as ``quickstart.py`` without asyncio.

``SemanticScholarSyncClient`` is generated from the async client and
exposes the same resources. It never starts an event loop, so it also works
inside a running loop, in Jupyter, and in threads.

Run: uv run python packages/bibliofabric/examples/semanticscholar/sync_quickstart.py
"""

from bibliofabric.semanticscholar import SemanticScholarSyncClient


def run(client: SemanticScholarSyncClient) -> None:
    paper = client.papers.get("10.1038/nature12373")
    print(paper.title, f"({paper.year})", "doi:", paper.doi)

    page = client.papers.search(
        query="protein folding",
        fields=["title", "year"],
        page_size=5,
    )
    print(f"search total: {page.total}")
    for paper in page.results:
        print(" ", paper.year, paper.title)

    for paper in client.papers.iterate(query="CRISPR", page_size=5, limit=10):
        print("iterated", paper.year, paper.title)


def main() -> None:
    with SemanticScholarSyncClient() as client:
        run(client)


if __name__ == "__main__":
    main()
