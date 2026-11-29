"""Content negotiation: one DOI in several metadata representations.

Run: uv run python packages/bibliofabric/examples/doi/formats.py
"""

import asyncio

from bibliofabric.doi import BIBTEX, RIS, DoiClient


async def main() -> None:
    async with DoiClient() as client:
        # A Crossref DOI: typed CSL JSON and BibTeX text.
        item = await client.csl("10.1038/nature12373")
        print("CSL JSON:", item.title)
        bib = await client.text("10.1038/nature12373", BIBTEX)
        print("BibTeX:", bib.splitlines()[0])

        # A DataCite DOI: its own JSON schema, schema.org JSON-LD, and RIS.
        record = await client.datacite("10.5281/zenodo.1238808")
        print("DataCite:", record.publisher, record.publication_year)
        thing = await client.schema_org("10.5281/zenodo.1238808")
        print("schema.org:", thing.type, thing.name)
        ris = await client.text("10.5281/zenodo.1238808", RIS)
        print("RIS:", ris.splitlines()[0])


if __name__ == "__main__":
    asyncio.run(main())
