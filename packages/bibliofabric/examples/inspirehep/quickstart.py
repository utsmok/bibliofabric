"""Core bibliofabric.inspirehep usage: get one record, search, formats, batch.

The INSPIRE-HEP API needs no credentials.

Run: uv run python packages/bibliofabric/examples/inspirehep/quickstart.py
"""

import asyncio

from bibliofabric.inspirehep import InspireHepClient


async def main() -> None:
    async with InspireHepClient() as client:
        # get accepts the recid as int, string, or record URL.
        record = await client.literature.get(451647)
        metadata = record.metadata
        assert metadata is not None  # every literature record carries metadata
        print(record.control_number, record.title, metadata.citation_count)

        page = await client.literature.search(
            query="topcite 1000+", sort="mostrecent", page_size=5
        )
        print(page.total, "records cited 1000+ times; first pages:")
        for record in page.results[:3]:
            print(" ", record.control_number, record.title)

        bibtex = await client.literature.formatted(451647, output_format="bibtex")
        print(bibtex.splitlines()[0])

        batch = await client.literature.batch_get(["4328", "451647"], field="id")
        for recid, record in sorted(batch.items()):
            print("batch", recid, record.title)

        author = await client.authors.by_orcid("0000-0002-9079-593X")
        print("author", author.display_name)

        async for experiment in client.experiments.iterate(page_size=100, limit=3):
            metadata = experiment.metadata
            assert metadata is not None
            print("iterated", metadata.legacy_name)


if __name__ == "__main__":
    asyncio.run(main())
