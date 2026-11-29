"""Look up Title Word Abbreviations (LTWA) for a word list.

The LTWA table lists word stems ("scienc-" for science titles), and each
stem carries the abbreviation ISO 4 prescribes. For each word the script
shows the closest stem row and its abbreviation.

Run: uv run python packages/bibliofabric/examples/issn/ltwa_abbreviations.py
"""

import asyncio

from bibliofabric.issn import IssnClient

WORDS = ["journal", "international", "science", "zeitschrift"]


async def main() -> None:
    async with IssnClient() as client:
        for word in WORDS:
            page = await client.ltwa.page(search=word)
            if not page.entries:
                print(f"{word}: nothing in the LTWA table")
                continue
            stem = page.entries[0]
            print(
                f"{word} -> {stem.abbreviation or 'no abbreviation'} "
                f"(stem {stem.word!r}, {stem.language})"
            )

        # The table also iterates page by page; languages narrows the rows.
        async for entry in client.ltwa.iterate(
            search="bio", languages=["ger"], limit=5
        ):
            print("iterated", entry.word, "->", entry.abbreviation or "-")


if __name__ == "__main__":
    asyncio.run(main())
