"""Look up one OSF preprint, search with filters, and read provider data.

The OSF API v2 needs no credentials for public reads.

Run: uv run python packages/bibliofabric/examples/osfpreprints/quickstart.py
"""

import asyncio

from bibliofabric.osfpreprints import OsfPreprintsClient, PreprintFilters


async def main() -> None:
    async with OsfPreprintsClient() as client:
        record = await client.preprints.get("muryv_v2")
        print(record.title, "-", record.provider_id, "v" + str(record.version))
        print("doi:", record.doi, "| landing page:", record.html_url)

        files = await client.preprints.storage_files("muryv_v2")
        for file in files:
            print("file:", file.name, file.size, "bytes")

        page = await client.preprints.search(
            PreprintFilters(provider="psyarxiv"),
            sort="-date_published",
            page_size=10,
        )
        print(f"{page.total} PsyArXiv preprints; newest:")
        for record in page.results[:3]:
            print(" ", record.id, record.date_published, "-", record.title)

        citation = await client.preprints.styled_citation("muryv_v2", "apa")
        print(citation.citation)

        providers = await client.providers.collect()
        print(f"{len(providers)} preprint providers")
        provider_page = await client.providers.preprints("osf", page_size=5)
        print(f"osf provider serves {provider_page.total} preprints")
        for record in provider_page.results:
            print(" ", record.id, "-", record.title)

        async for record in client.preprints.iterate(
            PreprintFilters(reviews_state="accepted"), limit=3
        ):
            print("iterated", record.id, record.reviews_state)


if __name__ == "__main__":
    asyncio.run(main())
