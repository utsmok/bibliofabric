"""Core bibliofabric.dspace usage: find the item behind a handle, list its files.

The client talks to one DSpace 7 installation and needs no credential. Set
DSPACE_BASE_URL to the installation, for example https://dspace.mit.edu.

Run: DSPACE_BASE_URL=https://dspace.mit.edu uv run python packages/bibliofabric/examples/dspace/quickstart.py
"""

import asyncio
import os
import sys

from bibliofabric.dspace import DspaceClient, split_handle

# A landing page URL, an hdl.handle.net URL, a bare handle, or a Harvard DASH
# purl (nrs.harvard.edu/urn-3:HUL.InstRepos:<id>).
LANDING_URL = "https://dspace.mit.edu/handle/1721.1/179826"


async def main() -> None:
    if not os.environ.get("DSPACE_BASE_URL"):
        sys.exit(
            "Set DSPACE_BASE_URL to the installation, for example https://dspace.mit.edu."
        )

    # The helper reads the installation and the handle out of a landing page.
    base_url, handle = split_handle(LANDING_URL)
    print("installation:", base_url, "handle:", handle)

    async with DspaceClient() as client:
        item = await client.items.find(handle)
        print(item.uuid, item.handle)
        print(" ", item.name)
        print(" issued:", item.values("dc.date.issued"))

        for bundle in await client.items.bundles(item):
            print(" bundle:", bundle.name)

        # ORIGINAL holds the deposited files; every page of the listing.
        for file in await client.items.files(item):
            print(
                f" {file.name}: {file.size_bytes} bytes,"
                f" {file.checksum.algorithm if file.checksum else None}"
                f" {file.checksum.value if file.checksum else None}"
            )


if __name__ == "__main__":
    asyncio.run(main())
