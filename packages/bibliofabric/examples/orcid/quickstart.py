"""Fetch a record, count its works, and search the ORCID registry.

The client reads ``ORCID_ACCESS_TOKEN`` (or ``ORCID_CLIENT_ID`` and
``ORCID_CLIENT_SECRET``) from the environment (or the root ``.env``) on
its own; reads also work without credentials. A token lifts the daily
quota; a missing or unusable one does not block the example.

Run: uv run python packages/bibliofabric/examples/orcid/quickstart.py
"""

import asyncio

from bibliofabric.orcid import OrcidClient

RECORD = "https://orcid.org/0000-0002-1694-233X"  # URLs and bare ids both work


async def main() -> None:
    async with OrcidClient() as client:
        record = await client.records.get(RECORD)
        person = record.person
        if person is not None and person.name is not None:
            name = person.name
            given = name.given_names.text if name.given_names else None
            family = name.family_name.text if name.family_name else None
            print("record:", given, family)

        works = await client.activities.works(RECORD)
        if works is not None:
            print(f"works section: {len(works.put_codes())} put codes")

        page = await client.records.search(query="Turing", page_size=5)
        print(f"search num-found: {page.total}")
        for result in page.results:
            identifier = result.orcid_identifier
            if identifier is not None:
                print(" ", identifier.path)

        async for result in client.records.iterate(
            query="crispr", page_size=5, limit=10
        ):
            identifier = result.orcid_identifier
            if identifier is not None:
                print("iterated", identifier.path)


if __name__ == "__main__":
    asyncio.run(main())
