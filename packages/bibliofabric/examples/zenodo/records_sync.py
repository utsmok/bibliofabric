"""The generated sync twin: search, fetch, and count without asyncio.

``ZenodoSyncClient`` is generated from the async client and exposes the
same methods. Public reads need no token; the optional ``ZENODO_API_TOKEN``
is picked up from the environment the same way.

Run: uv run python packages/bibliofabric/examples/zenodo/records_sync.py
"""

from bibliofabric.zenodo import ZenodoSyncClient, resource_type


def main() -> None:
    with ZenodoSyncClient() as client:
        page = client.records.search(
            query=resource_type("publication"),
            sort="mostrecent",
            page_size=5,
        )
        print(f"{page.total} recent publications")
        for record in page.results:
            print(record.id, record.title)

        record = client.records.get(page.results[0].id)
        print("fetched", record.id, "doi", record.doi)

        total = client.records.count(query=resource_type("dataset"))
        print(f"{total} datasets in total")


if __name__ == "__main__":
    main()
