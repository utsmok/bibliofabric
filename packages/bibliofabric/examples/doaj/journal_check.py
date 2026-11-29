"""Check a list of ISSNs against DOAJ and count their indexed articles.

Run: uv run python packages/bibliofabric/examples/doaj/journal_check.py
"""

import asyncio

from bibliofabric.doaj import DoajClient, issn_query
from bibliofabric.exceptions import NotFoundError

#: One compact ISSN, one journal outside DOAJ, one not-yet-checked title.
ISSNS = ["1932-6203", "00280836", "0028-0836", "1663-9812"]


async def main() -> None:
    async with DoajClient() as client:
        for issn in ISSNS:
            try:
                journal = await client.journals.get(issn)
            except NotFoundError:
                print(f"{issn}: not in DOAJ")
                continue
            articles = await client.articles.count(query=issn_query(issn))
            print(
                f"{issn}: {journal.title} ({journal.publisher_name}), "
                f"{articles} articles indexed"
            )


if __name__ == "__main__":
    asyncio.run(main())
