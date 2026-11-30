"""The generated sync twin of quickstart.py: the same calls without asyncio.

``MeshSyncClient`` is generated from the async client and exposes the same
methods. The MeSH RDF API needs no credentials.

Run: uv run python packages/bibliofabric/examples/mesh/sync_quickstart.py
"""

from bibliofabric.mesh import MeshSyncClient


def main() -> None:
    with MeshSyncClient() as client:
        hits = client.lookup.descriptors("asthma", match="startswith")
        for hit in hits[:5]:
            print(hit.resource, hit.label)

        descriptor = hits[0].resource.rsplit("/", 1)[-1]
        details = client.lookup.details(descriptor)
        print(
            details.descriptor,
            len(details.terms),
            "entry terms,",
            len(details.qualifiers),
            "qualifiers",
        )

        record = client.records.get(descriptor)
        print(record.identifier, record.label_text)

        # The REGEX filter keeps only the current copy of each resource;
        # without it the answer carries one row per MeSH year graph.
        csv_body = client.sparql.query_text(
            "SELECT ?d ?l WHERE { ?d <http://www.w3.org/2000/01/rdf-schema#label> "
            "'Asthma'@en . ?d <http://www.w3.org/2000/01/rdf-schema#label> ?l . "
            "FILTER(REGEX(STR(?d), '^http://id.nlm.nih.gov/mesh/[A-Z]')) }",
            output_format="CSV",
        )
        print(csv_body.splitlines()[:4])


if __name__ == "__main__":
    main()
