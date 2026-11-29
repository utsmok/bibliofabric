"""The generated sync twin of the DataCite client.

``DataCiteSyncClient`` is generated from the async client and exposes the
same methods; it never starts an event loop. The REST API needs no
credentials.

Run: uv run python packages/bibliofabric/examples/datacite/dois_sync.py
"""

from bibliofabric.datacite import DataCiteSyncClient, DoiFilters


def main() -> None:
    with DataCiteSyncClient() as client:
        doi = client.dois.get("10.5438/0012")
        print(doi.doi, doi.title, doi.state)

        page = client.dois.search(
            DoiFilters(provider_id="datacite"),
            query="fabric",
            sort="created",
            page_size=5,
        )
        print(f"{page.total} DataCite provider records match 'fabric'")
        for record in page.results:
            print(record.doi, record.publicationYear, record.title)

        for record in client.dois.iterate(
            DoiFilters(client_id="cern.zenodo"), limit=10
        ):
            print("iterated", record.doi)


if __name__ == "__main__":
    main()
