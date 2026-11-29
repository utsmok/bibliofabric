"""The same ISSN Portal workflow without an event loop: IssnSyncClient.

Run: uv run python packages/bibliofabric/examples/issn/sync_quickstart.py
"""

from bibliofabric.issn import IssnSyncClient


def main() -> None:
    with IssnSyncClient() as client:
        record = client.records.get("0028-0836")
        print(record.title, "-", record.format, "- ISSN-L", record.issn_l)

        cluster = client.issn_l.get("1476-4687")
        print(
            "cluster:",
            [(part.identifier, part.format) for part in cluster.has_part],
        )

        for entry in client.ltwa.iterate(search="journal", limit=5):
            print("iterated", entry.word, "->", entry.abbreviation or "-")


if __name__ == "__main__":
    main()
