"""List OpenAPC releases, read a pinned one, and count the harvest rows.

Without --zip the script lists the newest releases and resolves a pinned
one (no archive download). With --zip PATH it downloads the release archive
of the pinned release — about 120 MB — and counts the rows of each of the
five CSVs inside it.

Run: uv run python packages/bibliofabric/examples/openapc/releases.py
     uv run python packages/bibliofabric/examples/openapc/releases.py --zip /tmp/openapc.zip
"""

import argparse
import asyncio
from collections.abc import Iterator
from pathlib import Path

from bibliofabric.openapc import RELEASE_FILES, OpenapcClient

#: Releases listed from the head of the release history.
LISTED_RELEASES = 5
#: The version the example pins. A unique prefix is enough.
PINNED_VERSION = "v5.17.1"


async def main(dest: Path | None) -> None:
    async with OpenapcClient() as client:
        print("newest releases:")
        page = await client.releases.list()
        for release in page.results[:LISTED_RELEASES]:
            print(f"  {release.version}  {release.date}  {release.record_id}")

        pinned = await client.releases.resolve(version=PINNED_VERSION)
        print(f"pinned: {pinned.version} (record {pinned.record_id}, {pinned.date})")
        if not pinned.file_key:
            print("  the release carries no single archive file")
            return
        print(f"archive: {pinned.file_key} ({pinned.file_size} bytes)")

        if dest is None:
            print("pass --zip PATH to download the archive and count the rows")
            return
        path = await client.files.download_archive(pinned, dest)
        with client.files.open_archive(path, pinned) as archive:
            print(f"opened {archive.version} from {path}")
            for entity in RELEASE_FILES:
                rows = count_rows(archive.iter_rows(entity))
                print(f"  {entity}: {rows} rows")


def count_rows(rows: Iterator[dict[str, str]]) -> int:
    """Count the rows of one CSV without holding them in memory."""
    total = 0
    for _ in rows:
        total += 1
    return total


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--zip", metavar="PATH", help="destination file for the ~120 MB release zip"
    )
    args = parser.parse_args()
    asyncio.run(main(Path(args.zip) if args.zip else None))


if __name__ == "__main__":
    run()
