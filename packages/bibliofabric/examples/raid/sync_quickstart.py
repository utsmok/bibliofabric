"""Keep a local copy current with the RAiD sync windows.

Run: uv run python packages/bibliofabric/examples/raid/sync_quickstart.py
"""

from bibliofabric.raid import RaidSyncClient

HANDLE = "10.26259/488751"


def main() -> None:
    with RaidSyncClient() as client:
        # First sync: crawl everything, keep sources.syncFrom for next time.
        page = client.raids.search(page_size=100)
        print(f"{page.total} open-access RAiDs in the federation")
        sync_from = page.meta["sources"]["syncFrom"]
        print("syncFrom:", sync_from)

        # A later sync narrows the crawl to records changed since syncFrom.
        page = client.raids.search(page_size=5, updated_since=sync_from)
        print(f"{page.total} RAiDs changed at or after {sync_from}")

        # The same works for one service point's prefix listing.
        changed = client.raids.by_prefix("10.26259", updated_since=sync_from)
        print(f"{len(changed)} of them under prefix 10.26259")

        raid = client.raids.get(HANDLE)
        print(
            HANDLE, "updated at epoch", raid.metadata.updated if raid.metadata else None
        )


if __name__ == "__main__":
    main()
