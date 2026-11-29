"""Citations and references of one article: who cites it, what it cites.

Run: uv run python packages/bibliofabric/examples/europepmc/article_citations.py
"""

import asyncio

from bibliofabric.europepmc import EuropePmcClient

SEED = "MED:23903748"


def short(record: object) -> str:
    """Return one printable line for a reference or citation record."""
    title = getattr(record, "title", None) or "(no title)"
    year = getattr(record, "pub_year", None)
    source_id = f"{getattr(record, 'source', None)}:{getattr(record, 'id', None)}"
    return f"{source_id} {year} {title}"


async def main() -> None:
    async with EuropePmcClient() as client:
        seed = await client.articles.get(SEED)
        print(f"seed: {seed.title} (cited by {seed.cited_by_count})")

        # Page 1 of the citing articles. total comes from the API.
        citing = await client.articles.citations(SEED, page_size=5)
        print(f"\ncitations total: {citing.total}")
        for record in citing.results:
            print(short(record))

        # Page 1 of the articles this paper references.
        references = await client.articles.references(SEED, page_size=5)
        print(f"\nreferences total: {references.total}")
        for record in references.results:
            print(short(record))


if __name__ == "__main__":
    asyncio.run(main())
