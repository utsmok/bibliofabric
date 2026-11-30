"""Search DBLP publications, authors, and venues, and fetch one record page.

Run: uv run python packages/bibliofabric/examples/dblp/quickstart.py

DBLP fronts its servers with a proof-of-work challenge for first contact;
a plain browser visit once builds the cookie that scripts then reuse. If
the first call hangs on the challenge page, visit https://dblp.org in your
browser first, or see docs/dblp/upstream-quirks.md.
"""

import asyncio

from bibliofabric.dblp import DblpClient


async def main() -> None:
    async with DblpClient() as client:
        page = await client.publications.search(query="database", page_size=3)
        print(f"{page.total} publications match 'database'; first:")
        for row in page.results:
            print(" ", row.key, "-", row.title)

        page = await client.authors.search(query="gerhard weikum")
        author = page.results[0]
        print("author:", author.name, f"({author.pid}), notes:")
        for note in author.notes:
            print("  ", note.type, note.text)

        page = await client.venues.search(query="sigmod")
        print(f"{page.total} venues match 'sigmod'; first:", page.results[0].name)

        record = await client.records.get("journals/biodb/JoshiMKJIS25")
        print(
            "record:",
            record.pubtype,
            record.key,
            f"({len(record.authors)} authors, year {record.year})",
        )


if __name__ == "__main__":
    asyncio.run(main())
