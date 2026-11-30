"""Core bibliofabric.jufo usage: get one channel, search, identifier lookups.

The JUFO API needs no credentials.

Run: uv run python packages/bibliofabric/examples/jufo/quickstart.py
"""

import asyncio

from bibliofabric.jufo import JufoClient


async def main() -> None:
    async with JufoClient() as client:
        # get accepts the bare id, the digits as int, or the record URL of a hit.
        channel = await client.channels.get(
            "https://jufo-rest.csc.fi/v1.1/kanava/64592"
        )
        print(channel.name, "level", channel.level, "since", channel.year_start)
        print("level history:", channel.level_history)

        # The name search (nimi) narrows to one channel type per resource.
        page = await client.journals.search(query="artificial intelligence")
        print(f"{len(page.results)} hits (the API caps every answer at 100)")
        for hit in page.results[:3]:
            print(" hit:", hit.jufo_id, hit.name)

        # Identifier lookups return hit stubs; hydrate the record you need.
        hits = await client.book_publishers.by_isbn_prefix("978-87-74")
        for hit in hits[:2]:
            if hit.jufo_id is None:
                continue  # rows of channels that left the database carry no id
            publisher = await client.channels.get(hit.jufo_id)
            print("publisher:", publisher.name, publisher.isbn_prefixes)

        conference = await client.conferences.by_abbreviation("SIGCOMM")
        if conference and conference[0].jufo_id is not None:
            record = await client.channels.get(conference[0].jufo_id)
            print("conference:", record.name, record.abbreviation)


if __name__ == "__main__":
    asyncio.run(main())
