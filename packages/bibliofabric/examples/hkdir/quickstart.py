"""Look up a journal, list publishers, and read one journal's levels.

Run: uv run python packages/bibliofabric/examples/hkdir/quickstart.py
"""

import asyncio

from bibliofabric.hkdir import DbhFilter, HkdirClient


async def main() -> None:
    async with HkdirClient() as client:
        journal = await client.journals.get("478900")
        print(journal.original_tittel, journal.online_issn)
        print("level 2026:", journal.levels[2026])

        page = await client.publishers.search()
        print(len(page.results), "publishers")

        page = await client.journals.search(
            filters=DbhFilter(
                variabel="Original tittel", filter="like", values=["%Nature%"]
            )
        )
        for row in page.results[:5]:
            print(row.tidsskrift_id, row.original_tittel)

        page = await client.journal_levels.search(
            filters=DbhFilter(
                variabel="Tidsskrift id", filter="item", values=["478900"]
            )
        )
        for row in page.results:
            print(row.year, row.level)


if __name__ == "__main__":
    asyncio.run(main())
