"""Bigquery a list of bibcodes and export the result as BibTeX.

Run: uv run python packages/bibliofabric/examples/nasads/export_records.py

The bigquery route allows about 100 requests per day per user; this script
spends one of them.
"""

import asyncio

from bibliofabric.nasads import NasAdsClient

BIBCODES = [
    "1907AN....174...59.",
    "1908PA.....16..445.",
    "1989LNP...334..242S",
    "2015RaSc...50..916A",
]


async def main() -> None:
    async with NasAdsClient() as client:
        page = await client.records.bigquery(BIBCODES, select=["bibcode", "title"])
        print(f"bigquery matched {page.total} records:")
        for record in page.results:
            print(" ", record.bibcode, record.title[0] if record.title else "")

        result = await client.exports.export(
            BIBCODES, output_format="bibtex", sort="date asc"
        )
        print(result.msg)
        print(result.export)

        tokens = await client.tokens.parse('title:"transiting exoplanets"')
        print("query tokens:", [token.value for token in tokens.tokens])


if __name__ == "__main__":
    asyncio.run(main())
