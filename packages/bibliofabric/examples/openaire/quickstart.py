"""Quick-start example: look up one product, search, and walk projects.

Run with `uv run python packages/bibliofabric/examples/openaire/quickstart.py`. Anonymous
access works for read-only calls; set OPENAIRE_CLIENT_ID and
OPENAIRE_CLIENT_SECRET for the registered-service quota.
"""

import asyncio

from bibliofabric.openaire import OpenAireClient, ResearchProductsFilters


async def main() -> None:
    async with OpenAireClient() as client:
        # get() accepts internal OpenAIRE ids like 'doi_dedup___::<hash>'
        # and, for convenience, DOIs (bare or resolver URLs), which resolve
        # through the pids.value filter.
        record = await client.research_products.get(
            "https://doi.org/10.1038/nature12373"
        )
        print(record.main_title, record.doi)

        page = await client.research_products.search(
            ResearchProductsFilters(type="publication"),
            query="graph neural networks",
            page_size=5,
        )
        print(f"{page.total} matches")
        for product in page.results:
            print(product.id, product.main_title)

        count = 0
        async for project in client.projects.iterate(limit=10):
            print(project.id, project.code or project.acronym)
            count += 1
        print(f"iterated {count} projects")


if __name__ == "__main__":
    asyncio.run(main())
