"""JUFO v2 usage with the generated sync twin.

The JUFO API needs no credentials.

Run: uv run python packages/bibliofabric/examples/jufo/sync_v2_quickstart.py
"""

from bibliofabric.jufo import JufoSyncClient, V2SearchFilters


def main() -> None:
    with JufoSyncClient() as client:
        page = client.v2.searches.search(
            V2SearchFilters(name="nature", channel_type="series"),
            page_size=3,
        )
        for record in page.results:
            print(record.jufo_id, record.title, "level", record.level)

        conference = client.v2.channels.get(58044)
        print(conference.abbreviation, "-", conference.title)

        channels = client.v2.searches.by_issn("0028-0887")
        record = channels[0]
        external = record.external
        license = external.license if external else None
        print(record.title, "sa_published:", license.sa_published if license else None)


if __name__ == "__main__":
    main()
