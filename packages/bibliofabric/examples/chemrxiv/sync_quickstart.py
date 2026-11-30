"""Sync variant of quickstart.py.

Run: uv run python packages/bibliofabric/examples/chemrxiv/sync_quickstart.py

The public chemrxiv.org API endpoint retired on 2026-01-21; this script runs
against the Cambridge Open Engage demo instance. Point BASE_URL at a live
Engage host to run it there.
"""

from bibliofabric.chemrxiv import ChemRxivSyncClient

BASE_URL = "https://www.cambridge.org/engage/coe/public-api/v1"


def main() -> None:
    with ChemRxivSyncClient(base_url=BASE_URL) as client:
        page = client.items.search(query="preprint", page_size=3)
        print(f"{page.total} matches; first rows:")
        for item in page.results:
            print(" ", item.id, item.title)

        categories = client.categories.search()
        print(f"{categories.total} categories")
        print("api version:", client.api_version())


if __name__ == "__main__":
    main()
