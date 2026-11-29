"""One DOI through the REST API and the GraphQL API of DataCite.

The two APIs cover the same records: REST returns typed models page by
page, GraphQL answers plain dictionaries and joins related records in one
request. Neither needs credentials. DataCite retires GraphQL in July
2027, so prefer the REST client for new code.

Run: uv run python packages/bibliofabric/examples/datacite/rest_vs_graphql.py
"""

import asyncio

from bibliofabric.datacite import DataCiteClient

DOI = "https://doi.org/10.5438/0012"

QUERY = """
query($id: ID!) {
  work(id: $id) {
    doi
    titles { title }
    publicationYear
    citationCount
  }
  works(query: "metadata schema", first: 5) {
    totalCount
    nodes { doi publicationYear }
    pageInfo { hasNextPage endCursor }
  }
}
"""


async def main() -> None:
    async with DataCiteClient() as client:
        # REST: one typed record, normalized DOI.
        doi = await client.dois.get(DOI)
        print("REST:", doi.doi, doi.title, doi.publicationYear)

        # GraphQL: the same record plus a connection search in one request.
        data = await client.graphql.query(QUERY, variables={"id": DOI})
        work = data["work"]
        print(
            "GraphQL:",
            work["doi"],
            work["titles"][0]["title"],
            work["publicationYear"],
        )

        works = data["works"]
        print("GraphQL search:", works["totalCount"], "records")
        for node in works["nodes"]:
            print(" ", node["doi"], node["publicationYear"])
        print("more pages:", works["pageInfo"]["hasNextPage"])


if __name__ == "__main__":
    asyncio.run(main())
