"""Citations of a DOI, its citation count, and its Meta metadata.

Run: uv run python packages/bibliofabric/examples/opencitations/quickstart.py
"""

import asyncio

from bibliofabric.opencitations import OpenCitationsClient


async def main() -> None:
    async with OpenCitationsClient() as client:
        doi = "10.1108/jd-12-2013-0166"  # a bare DOI gains its doi: prefix

        citations = await client.index.citations(doi)
        print(f"{len(citations)} incoming citations, first rows:")
        for row in citations[:5]:
            print(" ", row.oci, "created", row.creation, "timespan", row.timespan)

        count = await client.index.citation_count(doi)
        print("citation count reported by the API:", count)

        records = await client.meta.metadata(doi)
        record = records[0]
        print(record.title, f"({record.pub_date}) in", record.venue)
        print("identifiers:", [str(i) for i in record.identifiers])


if __name__ == "__main__":
    asyncio.run(main())
