"""Batch DOI lookup, facets, scoped works, and error handling.

The client reads ``CROSSREF_MAILTO`` from the environment (or the root
``.env``) on its own; without it the example still runs, in the public pool.

Run: uv run python packages/bibliofabric/examples/crossref/batch_and_scopes.py
"""

import asyncio

from bibliofabric.crossref import CrossrefClient
from bibliofabric.exceptions import NotFoundError


async def main() -> None:
    async with CrossrefClient() as client:
        works = await client.works.batch_get_by_doi(
            [
                "https://doi.org/10.1038/Nature12373",
                "10.1109/TIP.2009.2037465",
                "10.9999/not-a-real-doi",
            ]
        )
        for doi, work in sorted(works.items()):
            print(doi, work.primary_title)
        print("missing DOIs are absent:", "10.9999/not-a-real-doi" not in works)

        facets = await client.works.facets(
            query="crispr", facets=("type-name",), count=5
        )
        print(facets["type-name"])

        page = await client.journals.works("20493630").search(page_size=3)
        for work in page.results:
            print("scoped", work.doi)

        try:
            await client.works.get("10.1/missing")
        except NotFoundError as error:
            print("not found:", error)


if __name__ == "__main__":
    asyncio.run(main())
