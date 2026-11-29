"""The sync client: versions by DOI and published-article links.

Run: uv run python packages/bibliofabric/examples/rxiv/rxiv_sync.py

RxivSyncClient has the same methods as RxivClient without ``await``.
published.by_doi() maps a preprint DOI to the journal article it became; the
same call works for medRxiv with ``server="medrxiv"``.
"""

from bibliofabric.rxiv import RxivSyncClient


def main() -> None:
    with RxivSyncClient() as client:
        versions = client.details.by_doi("10.1101/339747")
        newest = versions[-1]
        print(f"{len(versions)} versions; newest title: {newest.title}")

        for doi, server in [
            ("10.1101/2020.01.26.920165", "biorxiv"),
            ("10.1101/2020.06.10.20127670", "medrxiv"),
        ]:
            links = client.published.by_doi(doi, server=server)
            for link in links:
                print(
                    server,
                    link.preprint,
                    "->",
                    link.published_doi,
                    link.published_journal,
                )


if __name__ == "__main__":
    main()
