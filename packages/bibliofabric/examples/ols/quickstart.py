"""Core bibliofabric.ols usage: search, select, and one term by IRI.

The OLS4 API needs no credentials.

Run: uv run python packages/bibliofabric/examples/ols/quickstart.py
"""

import asyncio

from bibliofabric.ols import OlsClient


async def main() -> None:
    async with OlsClient() as client:
        page = await client.search("diabetes mellitus", ontology="efo", rows=5)
        print("search hits:", page.total)
        for term in page:
            print(" ", term.obo_id, term.label)

        terms = await client.select("alzheimer", ontology="efo", rows=3)
        print("select suggestions:")
        for term in terms:
            print(" ", term.short_form, term.label)

        term = await client.terms.get("efo", "http://www.ebi.ac.uk/efo/EFO_1001503")
        print(term.iri)
        print("  synonyms:", ", ".join(term.synonyms[:3]), "...")


if __name__ == "__main__":
    asyncio.run(main())
