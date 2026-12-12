"""The sync iCite client in a plain script, no event loop needed.

Run: uv run python packages/bibliofabric/examples/icite/sync_quickstart.py
"""

from bibliofabric.icite import ICiteSyncClient


def main() -> None:
    with ICiteSyncClient() as client:
        publication = client.pubs.get("22897185")
        print(publication.pmid, publication.title)
        for pmid, record in sorted(
            client.pubs.batch_get_by_pmid(["22897185", "28895972"]).items()
        ):
            print(pmid, "RCR", record.relative_citation_ratio)


if __name__ == "__main__":
    main()
