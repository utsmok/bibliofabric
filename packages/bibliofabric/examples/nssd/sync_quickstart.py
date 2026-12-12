"""The same NSSD walk with the generated sync client.

Run: uv run python packages/bibliofabric/examples/nssd/sync_quickstart.py
"""

from bibliofabric.nssd import NssdSyncClient


def main() -> None:
    with NssdSyncClient() as client:
        page = client.works.search(query="乡村振兴 AND 数字治理", page_size=5)
        for record in page.results:
            print(record.years, record.title, f"[{record.journal}]")


if __name__ == "__main__":
    main()
