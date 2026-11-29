"""List the files of a Zenodo record and download a small one to a temp dir.

Public reads need no token. The script searches open datasets, lists the
files of the first match, and downloads the smallest file under 1 MB into
a ``tempfile`` directory.

Run: uv run python packages/bibliofabric/examples/zenodo/files.py
"""

import asyncio
import tempfile
from pathlib import Path

from bibliofabric.zenodo import ZenodoClient, all_of, resource_type, term

MAX_BYTES = 1_000_000


async def main() -> None:
    async with ZenodoClient() as client:
        page = await client.records.search(
            query=all_of(resource_type("dataset"), term("access_right", "open")),
            sort="mostrecent",
            page_size=5,
        )

        listing = await client.records.files(page.results[0].id)
        print(f"files of record {page.results[0].id}:")
        for entry in listing.entries:
            size = entry.size or 0
            print(" ", entry.key, size, "bytes", entry.mimetype)

        # Pick the smallest file and stream it to a temporary directory.
        # download_file() writes to a file path and returns it.
        with tempfile.TemporaryDirectory() as tmp:
            for entry in sorted(listing.entries, key=lambda e: e.size or 0):
                if not entry.key or (entry.size or 0) > MAX_BYTES:
                    continue
                dest = await client.records.download_file(
                    page.results[0].id, entry.key, Path(tmp) / entry.key
                )
                print(f"downloaded {dest.name} ({dest.stat().st_size} bytes)")
                break
            else:
                print("no file under 1 MB in the first record")


if __name__ == "__main__":
    asyncio.run(main())
