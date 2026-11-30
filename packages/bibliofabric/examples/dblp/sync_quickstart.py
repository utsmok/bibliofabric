"""The same DBLP calls as quickstart.py, without asyncio.

Run: uv run python packages/bibliofabric/examples/dblp/sync_quickstart.py

Like the async script, this one passes a pre-warmed `http_client=` that
carries the Anubis cookie from DBLP_ANUBIS_COOKIE.
"""

import os

import httpx

from bibliofabric.dblp import DblpSyncClient

#: The cookie name the Anubis challenge issues on dblp.org.
ANUBIS_COOKIE = "dblp_org-auth-8702d140"


def http_client() -> httpx.Client:
    """Return an HTTP client that carries the Anubis cookie when set."""
    cookie = os.environ.get("DBLP_ANUBIS_COOKIE")
    cookies = {ANUBIS_COOKIE: cookie} if cookie else None
    return httpx.Client(cookies=cookies)


def main() -> None:
    with http_client() as http, DblpSyncClient(http_client=http) as client:
        page = client.publications.search(query="database", page_size=3)
        print(f"{page.total} publications match 'database'; first:")
        for row in page.results:
            print(" ", row.key, "-", row.title)

        page = client.authors.search(query="gerhard weikum")
        author = page.results[0]
        print("author:", author.name, f"({author.pid})")

        record = client.records.get("journals/biodb/JoshiMKJIS25")
        print(
            "record:",
            record.pubtype,
            record.key,
            f"({len(record.authors)} authors, year {record.year})",
        )


if __name__ == "__main__":
    main()
