"""The same lookups through the generated sync client.

Run: uv run python packages/bibliofabric/examples/viaf/sync_quickstart.py
"""

from bibliofabric.viaf import ViafSyncClient


def main() -> None:
    with ViafSyncClient() as client:
        cluster = client.clusters.get("102333412")
        print(cluster.headings[0])

        total = client.clusters.count(query='local.corporateNames all "oclc"')
        print(f"{total} corporate clusters mention oclc")

        for hit in client.suggest.clusters("tolkien")[:3]:
            print(hit.term, hit.viaf_id)


if __name__ == "__main__":
    main()
