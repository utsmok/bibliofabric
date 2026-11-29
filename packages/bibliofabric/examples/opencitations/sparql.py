"""SPARQL queries against the Index and Meta datasets.

Run: uv run python packages/bibliofabric/examples/opencitations/sparql.py
"""

import asyncio

from bibliofabric.opencitations import OpenCitationsClient

INDEX_QUERY = (
    "SELECT ?ci ?citing ?cited WHERE { "
    "?ci <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> "
    "<http://purl.org/spar/cito/Citation> ; "
    "<http://purl.org/spar/cito/hasCitingEntity> ?citing ; "
    "<http://purl.org/spar/cito/hasCitedEntity> ?cited } LIMIT 5"
)

META_QUERY = (
    "CONSTRUCT { ?br <http://purl.org/dc/terms/title> ?title } "
    "WHERE { ?br <http://purl.org/dc/terms/title> ?title } LIMIT 5"
)


async def main() -> None:
    async with OpenCitationsClient() as client:
        # The JSON answer parses into typed rows.
        result = await client.index.sparql(INDEX_QUERY)
        for row in result.rows():
            print(row["citing"], "cites", row["cited"])

        # A CONSTRUCT query returns a graph; sparql_text gives the raw body.
        turtle = await client.meta.sparql_text(META_QUERY, output_format="turtle")
        print(turtle[:400])


if __name__ == "__main__":
    asyncio.run(main())
