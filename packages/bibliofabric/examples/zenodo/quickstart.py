"""Search Zenodo records, fetch one, and iterate a bounded result stream.

Public reads need no token; set the optional ``ZENODO_API_TOKEN`` to raise
the page size cap from 25 to 100.

Run: uv run python packages/bibliofabric/examples/zenodo/quickstart.py
"""

import asyncio

from bibliofabric.zenodo import ZenodoClient, all_of, resource_type, term


async def main() -> None:
    async with ZenodoClient() as client:
        page = await client.records.search(
            query="galaxy "
            + all_of(resource_type("dataset"), term("access_right", "open")),
            sort="bestmatch",
            page_size=5,
        )
        print(f"{page.total} open datasets match 'galaxy'")
        for record in page.results:
            print(record.id, record.doi, record.title)

        # get() accepts the bare id, a record URL, a DOI, or a doi.org URL;
        # concept ids answer with the newest version.
        first = page.results[0]
        record = await client.records.get(first.id)
        print("fetched", record.id, record.title)
        print("concept", record.concept_id, "files", len(record.files))

        async for record in client.records.iterate(query="galaxy", limit=10):
            print("iterated", record.id, record.title)


if __name__ == "__main__":
    asyncio.run(main())
