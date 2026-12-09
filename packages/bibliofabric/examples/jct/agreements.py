"""List the JCT Transformative Agreement Index and read one agreement sheet.

Run: uv run python packages/bibliofabric/examples/jct/agreements.py
     uv run python packages/bibliofabric/examples/jct/agreements.py --sheet wiley2022bibsam
     uv run python packages/bibliofabric/examples/jct/agreements.py --land /tmp/jct-landing

The script lists every row of the CC0 index, fetches the sheet of one
agreement (rows plus raw bytes in one request), and with --land drops
the index and the sheet into a landing folder first and parses from the
landed bytes, the way journal-browser does.
"""

import argparse
import asyncio
from pathlib import Path

from bibliofabric.jct import (
    AgreementIndexEntry,
    AgreementSheetRow,
    JctClient,
    iter_index_rows,
    iter_sheet_rows,
)

#: Rows printed from the head of the index.
PREVIEW_ROWS = 5


def preview(entry: AgreementIndexEntry) -> str:
    relationship = f" [{entry.relationship}]" if entry.relationship else ""
    return f"  {entry.esac_id}{relationship} ends {entry.end_date or '?'}"


async def main(sheet_esac: str | None, landing: Path | None) -> None:
    mailto = "openaccess-support@utwente.nl"
    async with JctClient(mailto=mailto) as client:
        if landing is not None:
            path = await client.agreements.download(landing / "index.csv")
            print(f"landed index: {path}")
            index = list(iter_index_rows(path.read_bytes(), AgreementIndexEntry))
        else:
            index = await client.agreements.list()
        fetchable = [entry for entry in index if entry.esac_id and entry.data_url]
        print(
            f"index rows: {len(index)} (fetchable sheets: {len(fetchable)}, "
            f"rows without a Data URL: {len(index) - len(fetchable)})"
        )
        for entry in index[:PREVIEW_ROWS]:
            print(preview(entry))
        duplicates = {
            esac
            for esac in {entry.esac_id for entry in index}
            if sum(1 for entry in index if entry.esac_id == esac) > 1
        }
        print(f"agreements with several relationship groups: {len(duplicates)}")

        entry = next(
            (
                row
                for row in fetchable
                if row.esac_id == (sheet_esac or fetchable[0].esac_id)
            ),
            fetchable[0],
        )
        print(f"sheet of {entry.esac_id}: {entry.data_url}")
        if landing is not None:
            name = f"{entry.esac_id}.csv"
            path = await client.sheets.download(entry.data_url, landing / name)
            print(f"landed sheet: {path}")
            content = path.read_bytes()
            rows = list(iter_sheet_rows(content, AgreementSheetRow))
        else:
            sheet = await client.sheets.fetch(entry.data_url)
            content = sheet.content
            rows = sheet.rows
        journals = {row.journal_name for row in rows if row.journal_name}
        institutions = {row.institution_name for row in rows if row.institution_name}
        print(
            f"  {len(rows)} rows, {len(journals)} journals, "
            f"{len(institutions)} institutions, {len(content)} bytes landed"
        )
        first = rows[0]
        print(f"  first journal: {first.journal_name or '(none)'}")
        print(f"  first institution: {first.institution_name or '(none)'}")


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sheet",
        metavar="ESAC_ID",
        help="fetch this agreement's sheet instead of the first index row",
    )
    parser.add_argument(
        "--land",
        metavar="DIR",
        help="download index and sheet into DIR and parse from the files",
    )
    args = parser.parse_args()
    asyncio.run(main(args.sheet, Path(args.land) if args.land else None))


if __name__ == "__main__":
    run()
