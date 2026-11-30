"""Search the GND, fetch one record, suggest, and download a small bulk set.

Run: uv run python packages/bibliofabric/examples/lobidgnd/quickstart.py
"""

import asyncio

from bibliofabric.lobidgnd import GndFilter, LobidGndClient, iter_gnd_jsonl


async def main() -> None:
    async with LobidGndClient() as client:
        # One authority record by GND number (URLs work too).
        goethe = await client.authorities.get("118540238")
        print(goethe.preferred_name, f"({goethe.date_of_birth[0]})")
        print("occupations:", [node.label for node in goethe.profession_or_occupation])

        # A search with an entity type filter.
        page = await client.authorities.search(
            query="preferredName:Twain",
            filters=GndFilter(entity_type="Person"),
            page_size=5,
        )
        print(f"total hits: {page.total}")
        for record in page.results:
            print(record.gnd_identifier, record.preferred_name)

        # Offset iteration over a query, stopped after 20 records.
        count = 0
        async for record in client.authorities.iterate(
            query="type:Country", page_size=10, limit=20
        ):
            count += 1
            print("iterated", record.gnd_identifier, record.preferred_name)

        # Autocomplete suggestions; ids are the d-nb.info URIs.
        for suggestion in await client.authorities.suggest("Wanderer"):
            print("suggest:", suggestion.label, "->", suggestion.id)

        # The JSONL bulk format streams every matching record to a file.
        path = await client.authorities.download_jsonl(
            "/tmp/gnd_countries.jsonl", query="type:Country"
        )
        print("bulk records:", sum(1 for _ in iter_gnd_jsonl(path)))


if __name__ == "__main__":
    asyncio.run(main())
