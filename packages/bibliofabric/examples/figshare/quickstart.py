"""Search Figshare articles, fetch one, and list its files.

Public reads need no token; set the optional ``FIGSHARE_API_TOKEN`` to
read private items.

Run: uv run python packages/bibliofabric/examples/figshare/quickstart.py
"""

import asyncio

from bibliofabric.figshare import ITEM_TYPE_IDS, FigshareClient


async def main() -> None:
    async with FigshareClient() as client:
        page = await client.articles.search(
            {"item_type": ITEM_TYPE_IDS["dataset"]},
            query="penguin tracking",
            sort="published_date:desc",
            page_size=5,
        )
        for article in page.results:
            print(article.id, article.doi, article.title)

        first = page.results[0]
        assert first.id is not None
        article = await client.articles.get(first.id)
        print("license:", article.license.name if article.license else None)
        print("authors:", [a.full_name for a in article.authors])

        newest = await client.articles.latest(page_size=3)
        print("newest:", [a.id for a in newest.results])

        collections = await client.collections.search(page_size=2)
        for collection in collections.results:
            assert collection.id is not None
            articles = await client.collections.articles(collection.id, page_size=2)
            print("collection", collection.id, "->", len(articles.results), "articles")


if __name__ == "__main__":
    asyncio.run(main())
