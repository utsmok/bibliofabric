"""List the files of a Dataverse dataset and download a small one to a temp dir.

Public reads need no API key. The script searches datasets, lists the
files of the newest version of the first match, and streams the smallest
file into a ``tempfile`` directory.

Run: uv run python packages/bibliofabric/examples/dataverse/files.py
"""

import asyncio
import tempfile
from pathlib import Path

from bibliofabric.dataverse import DataverseClient

MAX_BYTES = 1_000_000


async def main() -> None:
    async with DataverseClient() as client:
        page = await client.search.search(
            query="replication data",
            type="dataset",
            sort="date:desc",
            page_size=3,
        )
        dataset = page.results[0]

        # The files of one version page with limit and offset; :latest
        # is the version specifier.
        listing = await client.datasets.files(dataset.global_id or "", page_size=25)
        print(f"files of {dataset.global_id}:")
        for entry in listing.results:
            size = entry.data_file.filesize if entry.data_file else 0
            print(" ", entry.file_id, entry.label, size, "bytes")

        # Pick the smallest file and stream it to a temporary directory.
        # access.datafile() writes to a file path and returns it.
        with tempfile.TemporaryDirectory() as tmp:
            candidates = [
                e
                for e in listing.results
                if e.file_id is not None
                and e.data_file is not None
                and (e.data_file.filesize or 0) <= MAX_BYTES
            ]
            ranked = sorted(
                ((e.data_file.filesize if e.data_file else 0, e) for e in candidates),
                key=lambda pair: pair[0],
            )
            for size, entry in ranked:
                dest = await client.access.datafile(
                    entry.file_id or 0, Path(tmp) / (entry.label or "file")
                )
                print(f"downloaded {dest.name} ({size} bytes)")
                break
            else:
                print("no file under 1 MB in the first dataset")


if __name__ == "__main__":
    asyncio.run(main())
