"""Core bibliofabric.mesh usage: label lookups, one record, and a SPARQL query.

The MeSH RDF API needs no credentials.

Run: uv run python packages/bibliofabric/examples/mesh/quickstart.py
"""

import asyncio

from bibliofabric.mesh import MeshClient


async def main() -> None:
    async with MeshClient() as client:
        # Label to resource URI. match accepts exact, contains, startswith.
        hits = await client.lookup.descriptors("asthma", match="startswith")
        for hit in hits[:5]:
            print(hit.resource, hit.label)

        # The allowed qualifiers (subheadings) of the first descriptor.
        descriptor = hits[0].resource.rsplit("/", 1)[-1]
        for hit in (await client.lookup.qualifiers(descriptor))[:5]:
            print(descriptor, "allows", hit.label)

        # One record; get accepts the bare id, the full URI, or id.json.
        record = await client.records.get(descriptor)
        print(
            record.identifier, record.record_type.rsplit("#", 1)[-1], record.label_text
        )

        # SPARQL against the MeSH graph; the typed answer carries bindings.
        # The REGEX filter keeps only the current copy of each resource;
        # without it the answer carries one row per MeSH year graph.
        result = await client.sparql.query(
            "SELECT ?d ?l WHERE { ?d a <http://id.nlm.nih.gov/mesh/vocab#TopicalDescriptor> . "
            "?d <http://www.w3.org/2000/01/rdf-schema#label> 'Asthma'@en . "
            "?d <http://www.w3.org/2000/01/rdf-schema#label> ?l . "
            "FILTER(REGEX(STR(?d), '^http://id.nlm.nih.gov/mesh/[A-Z]')) }"
        )
        for row in result.rows():
            print(row)


if __name__ == "__main__":
    asyncio.run(main())
