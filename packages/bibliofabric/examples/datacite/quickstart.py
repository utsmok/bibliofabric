"""Look up one DataCite DOI, search DOIs, and iterate a bounded result stream.

The DataCite REST API needs no credentials.

Run: uv run python packages/bibliofabric/examples/datacite/quickstart.py
"""

import asyncio

from bibliofabric.datacite import DataCiteClient, DoiFilters


async def main() -> None:
    async with DataCiteClient() as client:
        # get() accepts a bare DOI ("doi:" prefix, doi.org URLs) and
        # normalizes the case for you.
        doi = await client.dois.get("https://doi.org/10.5438/0012")
        print(doi.doi, doi.title, doi.resource_type, doi.publicationYear)
        print("registered by", doi.client_id, "cited", doi.citationCount, "times")

        page = await client.dois.search(
            DoiFilters(client_id="cern.zenodo", resource_type_id="dataset"),
            query="photosynthesis",
            select=["doi", "titles", "publicationYear"],
            page_size=5,
        )
        print(f"{page.total} CERN Zenodo datasets match 'photosynthesis'")
        for record in page.results:
            print(record.doi, record.title)

        async for record in client.dois.iterate({"prefix": "10.5438"}, limit=10):
            print("iterated", record.doi, record.created)


if __name__ == "__main__":
    asyncio.run(main())
