"""Download the public DOAJ journal CSV, guarded behind --csv.

The export holds one row per DOAJ journal and is about 26 MB, so nothing
downloads without the flag. With --csv PATH the script fetches the file and
prints the first rows.

Run: uv run python packages/bibliofabric/examples/doaj/download_journal_csv.py
     uv run python packages/bibliofabric/examples/doaj/download_journal_csv.py --csv /tmp/doaj-journals.csv
"""

import argparse
import asyncio
from pathlib import Path

from bibliofabric.doaj import DoajClient, iter_journal_csv

#: Rows printed from the head of the CSV after a download.
PREVIEW_ROWS = 3


async def main(dest: Path | None) -> None:
    if dest is None:
        print(
            "The DOAJ journal CSV is about 26 MB. Pass --csv PATH to download "
            "it; without the flag nothing downloads."
        )
        return
    async with DoajClient() as client:
        path = await client.journals.download_csv(dest)
        print(f"downloaded {path}")
        for count, row in enumerate(iter_journal_csv(path), start=1):
            print(
                " ", row.get("Journal title"), row.get("Journal ISSN (print version)")
            )
            if count >= PREVIEW_ROWS:
                break


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv", metavar="PATH", help="destination file for the ~26 MB CSV export"
    )
    args = parser.parse_args()
    asyncio.run(main(Path(args.csv) if args.csv else None))


if __name__ == "__main__":
    run()
