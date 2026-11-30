"""Walk the CSV id directory and fetch one full record per item type.

The ``/object_ids`` route lists every id with its last-modified date; use
it to plan incremental harvests. Needs ``OPENPOLICYFINDER_API_KEY`` (a
``.env`` file in the repository root works).

Run: uv run python packages/bibliofabric/examples/openpolicyfinder/ids_walk.py
"""

import asyncio

from bibliofabric.openpolicyfinder import OpenPolicyFinderClient


async def main() -> None:
    async with OpenPolicyFinderClient() as client:
        entries = await client.object_ids.entries("repository", limit=10)
        for entry in entries:
            print(entry.id, entry.date_modified)

        # iterate() walks deeper than the 10000-record offset window by
        # paging with the id of the last row.
        count = 0
        async for _entry in client.object_ids.iterate("funder", limit=100):
            count += 1
        print(f"walked {count} funder ids")

        if entries:
            record = await client.repositories.get(entries[0].id)
            print(record.name[0].name, record.url)


if __name__ == "__main__":
    asyncio.run(main())
