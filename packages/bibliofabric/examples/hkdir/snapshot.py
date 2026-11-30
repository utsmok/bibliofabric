"""Download every publication-channel table and count the parsed rows.

The four bulk-csv snapshots total about 55 MB; the script keeps them in a
temporary directory and prints one line per table.

Run: uv run python packages/bibliofabric/examples/hkdir/snapshot.py [--keep DIR]
"""

import asyncio
import tempfile
from pathlib import Path

from bibliofabric.hkdir import (
    HkdirClient,
    Journal,
    JournalLevel,
    Publisher,
    PublisherLevel,
    iter_table_csv,
)

TABLES = [
    ("publishers", Publisher),
    ("journals", Journal),
    ("publisher_levels", PublisherLevel),
    ("journal_levels", JournalLevel),
]


async def main(dest: Path) -> None:
    async with HkdirClient() as client:
        for attribute, model in TABLES:
            resource = getattr(client, attribute)
            path = await resource.download_csv(dest / f"{attribute}.csv")
            rows = list(iter_table_csv(path, model))
            print(f"{attribute}: {len(rows)} rows ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]
    if "--keep" in args:
        directory = Path(args[args.index("--keep") + 1])
        directory.mkdir(parents=True, exist_ok=True)
    else:
        directory = Path(tempfile.mkdtemp(prefix="hkdir-snapshot-"))
    asyncio.run(main(directory))
    print("files in", directory)
