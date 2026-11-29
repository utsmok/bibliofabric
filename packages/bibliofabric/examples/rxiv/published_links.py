"""Published-article links for bioRxiv and medRxiv preprints.

Run: uv run python packages/bibliofabric/examples/rxiv/published_links.py

published.get() answers for both the preprint DOI and the published DOI;
published.collect() scans the ``pubs`` route over a date window with a
bound, so a small window costs one or two requests.
"""

import asyncio

from bibliofabric.exceptions import NotFoundError
from bibliofabric.rxiv import RxivClient

# An unknown DOI raises NotFoundError; see the try block below.
DOIS = [
    ("10.1101/2020.01.26.920165", "biorxiv"),
    ("10.1101/2020.06.10.20127670", "medrxiv"),
]


async def main() -> None:
    async with RxivClient() as client:
        for doi, server in DOIS:
            links = await client.published.get(doi, server=server)
            if not links:
                print(doi, "has no published article yet")
            for link in links:
                print(
                    link.preprint,
                    "->",
                    link.published_doi,
                    link.published_journal,
                    link.published_date,
                )

        articles = await client.published.collect(
            "biorxiv", "2021-03-08", "2021-03-10", limit=5
        )
        print(f"{len(articles)} bioRxiv preprints published over the window")
        for article in articles:
            print(article.preprint, "->", article.published_doi)

        try:
            await client.published.get("10.1101/00000000")
        except NotFoundError as error:
            print("not found:", error)


if __name__ == "__main__":
    asyncio.run(main())
