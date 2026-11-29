"""The sync twin: references, one citation by OCI, and an author lookup.

Run: uv run python packages/bibliofabric/examples/opencitations/sync_quickstart.py
"""

from bibliofabric.opencitations import OpenCitationsSyncClient


def main() -> None:
    with OpenCitationsSyncClient() as client:
        references = client.index.references("10.7717/peerj-cs.421")
        print(f"{len(references)} outgoing references, first rows:")
        for row in references[:3]:
            print(" ", row.oci, "timespan", row.timespan)

        citation = client.index.citation("oci:06101801781-06180334099")
        if citation is not None:
            print("citation", citation.oci, "created", citation.creation)
        else:
            print("no citation carries that OCI")

        # A bare ORCID iD gains its orcid: prefix.
        authored = client.meta.by_author("0000-0002-8420-0696")
        print(f"{len(authored)} works authored by that person, first rows:")
        for record in authored[:3]:
            print(" ", record.pub_date, record.title)


if __name__ == "__main__":
    main()
