"""Search HAL documents with the sync client.

Run: uv run python packages/bibliofabric/examples/hal/sync_quickstart.py
"""

from bibliofabric.hal import HalSyncClient


def main() -> None:
    with HalSyncClient() as client:
        document = client.documents.get("10.3390/microorganisms10122517")
        print(document.main_title, f"({document.produced_year})")

        page = client.documents.search(
            query="halId_s:hal-00999999",
            page_size=1,
            select=["docid", "halId_s", "title_s", "uri_s"],
        )
        print(f"total hits: {page.total}")
        if page.results:
            print(page.results[0].uri)

        collected = client.documents.collect(
            query="halId_s:hal-00564083", limit=1, select=["docid", "title_s"]
        )
        for record in collected:
            print(record.docid, record.main_title[:50])


if __name__ == "__main__":
    main()
