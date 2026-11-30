"""Search DBLP publications, authors, and venues, and fetch one record page.

Run: uv run python packages/bibliofabric/examples/dblp/quickstart.py

DBLP fronts every host with an Anubis proof-of-work challenge, and the
client does not solve challenges. Solve it once in a browser at
https://dblp.org, export the issued `dblp_org-auth-8702d140`
value as DBLP_ANUBIS_COOKIE, and the script passes it to the client through
a pre-warmed `http_client=`. Without the cookie the first call returns the
challenge page instead of JSON; see docs/dblp/upstream-quirks.md.
"""

import asyncio
import os

import httpx

from bibliofabric.dblp import DblpClient

#: The cookie name the Anubis challenge issues on dblp.org.
ANUBIS_COOKIE = "dblp_org-auth-8702d140"


def http_client() -> httpx.AsyncClient:
    """Return an HTTP client that carries the Anubis cookie when set."""
    cookie = os.environ.get("DBLP_ANUBIS_COOKIE")
    cookies = {ANUBIS_COOKIE: cookie} if cookie else None
    return httpx.AsyncClient(cookies=cookies)


async def main() -> None:
    async with http_client() as http, DblpClient(http_client=http) as client:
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
