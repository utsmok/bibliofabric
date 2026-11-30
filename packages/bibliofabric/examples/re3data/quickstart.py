"""Search repositories with filters, then read one full description.

Run: uv run python packages/bibliofabric/examples/re3data/quickstart.py

No credentials are needed. re3data publishes no rate limit; the client
paces itself at two requests per second on one connection.
"""

import asyncio

from bibliofabric.re3data import Re3dataClient, Re3dataFilters


async def main() -> None:
    async with Re3dataClient() as client:
        page = await client.repositories.search(
            filters=Re3dataFilters(countries="NZL", types="institutional")
        )
        print(f"{len(page.results)} institutional repositories in New Zealand")
        for summary in page.results[:5]:
            print(" ", summary.id, "-", summary.name)

        repository = await client.repository.get("r3d100010468")
        print(repository.name, f"({repository.re3data_id})")
        print("subjects:", [subject.subject_name for subject in repository.subjects])
        print("apis:", [(api.api_type, api.api_url) for api in repository.apis])
        print(
            "pid systems:", repository.pid_systems, "versioning:", repository.versioning
        )


if __name__ == "__main__":
    asyncio.run(main())
