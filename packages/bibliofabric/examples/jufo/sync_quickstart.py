"""The same calls as quickstart.py, with the generated sync client.

Run: uv run python packages/bibliofabric/examples/jufo/sync_quickstart.py
"""

from bibliofabric.jufo import JufoSyncClient


def main() -> None:
    with JufoSyncClient() as client:
        channel = client.channels.get("64592")
        print(channel.name, "level", channel.level, "since", channel.year_start)

        page = client.journals.search(query="artificial intelligence")
        for hit in page.results[:3]:
            print(" hit:", hit.jufo_id, hit.name)

        hits = client.conferences.by_abbreviation("SIGCOMM")
        if hits and hits[0].jufo_id is not None:
            record = client.channels.get(hits[0].jufo_id)
            print("conference:", record.name, record.abbreviation, record.type)


if __name__ == "__main__":
    main()
