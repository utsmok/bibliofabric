"""Signposting of DOIs and landing pages, with the async client.

Run: uv run python packages/bibliofabric/examples/signposting/quickstart.py
"""

import asyncio

from bibliofabric.signposting import SignpostingClient


async def main() -> None:
    async with SignpostingClient() as client:
        # A DOI resolves through doi.org to its landing page first.
        result = await client.resolve_doi("10.34894/SRSB8I")
        print("landing page:", result.url, "status", result.status)
        print("cite-as:", [link.href for link in result.cite_as])
        for link in result.items:
            print("item:", link.href, "as", link.media_type)
        print("license:", [link.href for link in result.licenses])
        print("metadata:", [link.media_type for link in result.describedby])

        # A landing page URL is resolved directly.
        zenodo = await client.resolve("https://zenodo.org/records/1238808")
        print("\nzenodo landing page:", zenodo.url)
        print("types:", [link.href for link in zenodo.types])
        if zenodo.linkset is not None:
            for group in zenodo.linkset.groups:
                print("linkset group:", group.anchor, len(group.links), "links")


if __name__ == "__main__":
    asyncio.run(main())
