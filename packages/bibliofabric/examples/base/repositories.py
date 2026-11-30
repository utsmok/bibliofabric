"""List the repositories of a BASE collection and read one profile.

Run: uv run python packages/bibliofabric/examples/base/repositories.py

Needs a whitelisted IP or an apikey (BASE_API_KEY in a .env file). The
interface paces requests at one per second.
"""

import asyncio

from bibliofabric.base import BaseClient


async def main() -> None:
    async with BaseClient() as client:
        # Repositories in Europe (the pre-defined collection "ceu").
        repositories = await client.repositories.list(coll="ceu")
        print(len(repositories), "repositories in ceu")
        first = repositories[0]
        print(first.internal_name, first.name_en)

        # The record counts of one repository, named by internal name.
        if repositories and first.internal_name is not None:
            profile = await client.repositories.profile(first.internal_name)
            print(profile.name_en)
            print(
                "records:", profile.num_records, "open access:", profile.num_oa_records
            )


if __name__ == "__main__":
    asyncio.run(main())
