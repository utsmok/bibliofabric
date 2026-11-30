"""List the Dryad reports and download the public dataset files by digest.

Run: uv run python packages/bibliofabric/examples/dryad/reports_and_files.py
"""

import asyncio
import csv
import tempfile
from pathlib import Path

from bibliofabric.dryad import DryadClient


async def main() -> None:
    async with DryadClient() as client:
        names = await client.reports.names()
        print("scheduled reports:", names)

        # The index can answer an empty list, and the report route has
        # answered 404 in the past; the client sends Accept: */*.
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "report.csv"
            if not names:
                print("the report index is empty right now")
            else:
                try:
                    await client.reports.download(names[0], dest)
                    with dest.open(newline="") as handle:
                        rows = list(csv.reader(handle))
                    print(f"{names[0]}: {len(rows) - 1} rows, header {rows[0]}")
                except Exception as error:  # noqa: BLE001 - report demo
                    print(f"{names[0]} is not served right now: {error}")

        # Find every public copy of a file by its checksum.
        digest = "b52af8901f4407b559a42a7273907681"
        same = await client.files.by_digest(digest)
        print(f"{same.total} public files carry digest {digest}")
        for file in same.results:
            print(file.id, file.path, file.mime_type)


if __name__ == "__main__":
    asyncio.run(main())
