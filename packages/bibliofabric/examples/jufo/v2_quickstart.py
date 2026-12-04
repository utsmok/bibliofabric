"""JUFO v2 usage: paged full-record search and channel records.

The JUFO API needs no credentials.

Run: uv run python packages/bibliofabric/examples/jufo/v2_quickstart.py
"""

import asyncio

from bibliofabric.jufo import JufoClient, V2SearchFilters


async def main() -> None:
    async with JufoClient() as client:
        # Every v2 search hit is a full record; there is no stub step.
        page = await client.v2.searches.search(
            V2SearchFilters(name="nature", channel_type="series"),
            page_size=3,
        )
        for record in page.results:
            print(record.jufo_id, record.title, "level", record.level)

        # A channel by id; the record URL of a hit addresses it too.
        conference = await client.v2.channels.get(
            "https://jufo-rest.csc.fi/v2.0/channel/58044"
        )
        print(conference.abbreviation, "-", conference.title)

        # Identifier lookup; external.license carries the self-archiving licenses.
        channels = await client.v2.searches.by_issn("0028-0887")
        record = channels[0]
        external = record.external
        license = external.license if external else None
        print(record.title, "sa_published:", license.sa_published if license else None)


if __name__ == "__main__":
    asyncio.run(main())
