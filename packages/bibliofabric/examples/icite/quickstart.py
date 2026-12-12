"""Core bibliofabric.icite usage: fetch one publication, batch by PMID.

The iCite API needs no credentials and covers PubMed biomedicine records only.

Run: uv run python packages/bibliofabric/examples/icite/quickstart.py
"""

import asyncio

from bibliofabric.icite import ICiteClient


async def main() -> None:
    async with ICiteClient() as client:
        # get accepts the bare PMID or the pubmed.ncbi.nlm.nih.gov URL form.
        publication = await client.pubs.get("https://pubmed.ncbi.nlm.nih.gov/22897185/")
        print(publication.pmid, publication.title)
        print(
            "  RCR",
            publication.relative_citation_ratio,
            "| APT",
            publication.apt,
            "| citations",
            publication.citation_count,
        )

        result = await client.pubs.batch_get_by_pmid(
            ["22897185", "28895972", "99999999"]
        )
        for pmid, record in sorted(result.items()):
            print(pmid, "RCR", record.relative_citation_ratio)
        # ids iCite does not know are silently absent from the result.
        print("fetched", len(result), "of 3 requested")


if __name__ == "__main__":
    asyncio.run(main())
