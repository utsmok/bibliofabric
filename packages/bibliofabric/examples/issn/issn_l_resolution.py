"""Resolve ISSN-L clusters online, or offline from the downloaded table.

The ISSN-L of an ISSN groups its print and online media into one cluster.
The script resolves a handful of ISSNs through the Portal; with --table it
also reads the public ISSN-L table zip (about 27 MB, downloaded once).

Run: uv run python packages/bibliofabric/examples/issn/issn_l_resolution.py
     uv run python packages/bibliofabric/examples/issn/issn_l_resolution.py --table /tmp/issnltables.zip
"""

import argparse
import asyncio
from pathlib import Path

from bibliofabric.exceptions import NotFoundError
from bibliofabric.issn import IssnClient, iter_issn_to_issn_l, require_issn

#: Nature print, a valid lowercase check digit, an unregistered ISSN.
ISSNS = ["0028-0836", "2434-561x", "9999-9994"]


async def main(table: Path | None) -> None:
    async with IssnClient() as client:
        print("online resolution:")
        for issn in ISSNS:
            try:
                cluster = await client.issn_l.get(issn)
            except NotFoundError:
                print(f"  {issn}: unregistered")
                continue
            media = ", ".join(
                f"{part.identifier} ({part.format})" for part in cluster.has_part
            )
            print(f"  {issn} -> ISSN-L {cluster.issn_l}: {media}")

        if table is None:
            print(
                "\npass --table PATH to also look the ISSNs up in the "
                "downloadable ISSN-L table (about 27 MB)"
            )
            return
        if not table.exists():
            print(f"\ndownloading the ISSN-L table to {table} ...")
            await client.issn_l.download_table(table)
        print("\nfrom the downloaded table:")
        wanted = {require_issn(issn) for issn in ISSNS}
        for link in iter_issn_to_issn_l(table):
            if link.issn in wanted:
                print(f"  {link.issn} -> {link.issn_l} (medium {link.medium})")


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--table",
        metavar="PATH",
        help="path of the ISSN-L table zip; downloads it when missing",
    )
    args = parser.parse_args()
    asyncio.run(main(Path(args.table) if args.table else None))


if __name__ == "__main__":
    run()
