"""The generated sync twin of quickstart.py.

``InternetArchiveScholarSyncClient`` is generated from the async client and
exposes the same methods without ``async``. The API needs no credentials.

Run: uv run python packages/bibliofabric/examples/internetarchivescholar/sync_quickstart.py
"""

from bibliofabric.internetarchivescholar import InternetArchiveScholarSyncClient

DOI = "10.1371/journal.pone.0000308"


def main() -> None:
    with InternetArchiveScholarSyncClient() as client:
        release = client.releases.by_doi(DOI)
        print(release.doi, release.pmid, release.release_year)

        work = client.releases.work(release.id or "")
        print("work:", work.id)

        # The route answers 302; the client reads the Location and does not
        # follow it. The two misses raise ReleaseNotFoundError and
        # NoFulltextError.
        capture = client.releases.lookup_fulltext("doi", DOI)
        print("archived copy:", capture.capture_url)
        print("captured", capture.captured_at, "original", capture.original_url)


if __name__ == "__main__":
    main()
