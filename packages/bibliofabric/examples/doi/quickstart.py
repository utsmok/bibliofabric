"""Registration agencies, CSL JSON metadata, and the landing page of a DOI.

Run: uv run python packages/bibliofabric/examples/doi/quickstart.py
"""

import asyncio

from bibliofabric.doi import DoiClient


async def main() -> None:
    async with DoiClient() as client:
        dois = ["10.1038/nature12373", "10.5281/zenodo.1238808", "10.9999/nope"]
        for answer in await client.agencies(dois):
            # An unknown DOI answers with a status string instead of an agency.
            print(answer.doi, "->", answer.agency or answer.status)

        # Resolver URLs and doi: prefixes are accepted alongside bare DOIs.
        item = await client.csl("https://doi.org/10.1038/nature12373")
        print(item.title, "in", item.container_title)

        print("landing page:", await client.landing_url("10.1038/nature12373"))


if __name__ == "__main__":
    asyncio.run(main())
