"""Core bibliofabric.softwareheritage usage: visits, snapshots, origin search.

The archive API needs no credentials. The client paces itself to one request
every 30 seconds by default so that an anonymous caller never hits the
120-requests-per-hour limit; these settings keep this example fast while it
stays polite.

Run: uv run python packages/bibliofabric/examples/softwareheritage/quickstart.py
"""

import asyncio

from bibliofabric.softwareheritage import (
    SoftwareHeritageClient,
    SoftwareHeritageSettings,
)


async def main() -> None:
    settings = SoftwareHeritageSettings(
        _env_file=None,
        max_requests_per_second=0.5,
        max_concurrency=1,
    )
    async with SoftwareHeritageClient(settings=settings) as client:
        # The latest visit of an origin carries the snapshot id.
        visit = await client.origins.visit_latest("https://github.com/hylang/hy")
        assert visit.snapshot is not None
        print("visit", visit.visit, visit.status, "snapshot", visit.snapshot)

        # Branch pages walk Link headers; one page lists up to branches_count.
        snapshot = await client.snapshots.get(visit.snapshot, branches_count=5)
        for name, branch in sorted(snapshot.branches.items())[:5]:
            print("branch", name, "->", branch.target, branch.target_type)

        # Origin search reports the total in a header the client reads.
        page = await client.origins.search(query="hylang", page_size=5)
        print(page.total, "matching origins")
        for origin in page.results:
            print(" ", origin.url, origin.nb_visits, "visits")


if __name__ == "__main__":
    asyncio.run(main())
